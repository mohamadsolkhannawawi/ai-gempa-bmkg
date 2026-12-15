"""Read the same endpoints as Trace via the Compose nginx proxy.

Run inside the API service, where the demo account is already configured.
Only a normal login and read requests are made. Never emit request bodies,
authenticated URLs or exception messages containing connection details.
"""
import json
import os
import time
from collections import Counter
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import requests
from simple_websocket import Client

API = "http://web/api/v1"
WS = "ws://web"


def read(session, route, **params):
    response = session.get(API + route, params=params, timeout=12)
    if response.status_code != 200 or not response.json().get("status"):
        raise AssertionError(f"GET {route.split('/')[1]} HTTP {response.status_code}")
    return response.json()["data"]


def waveform(token, channels, seconds=45):
    client = Client.connect(WS + "/socket.io/?EIO=4&transport=websocket")
    first, last = {}, {}
    updates = Counter()
    try:
        assert client.receive(timeout=8).startswith("0"), "Engine.IO did not open"
        client.send("40" + json.dumps({"token": token}))
        assert client.receive(timeout=10).startswith("40"), "Socket.IO did not authenticate"
        for channel in channels:
            client.send("42" + json.dumps(["waveform", channel]))
        until = time.monotonic() + seconds
        while time.monotonic() < until:
            raw = client.receive(timeout=2)
            if raw == "2":
                client.send("3")
            if not raw or not raw.startswith("42"):
                continue
            name, packets = json.loads(raw[2:])
            kind, channel = name.split("-", 1)
            if channel not in channels or not packets:
                continue
            end = max(row["endtime"] for row in packets if row["waveform"])
            if kind == "data":
                first.setdefault(channel, end)
            if kind == "delta" and channel in first and end > last.get(channel, first[channel]):
                last[channel] = end
                updates[channel] += 1
            if all(updates[s] >= 2 for s in channels):
                break
        for channel in channels:
            print("Trace", channel, first.get(channel), last.get(channel), "new packets", updates[channel], flush=True)
        assert all(updates[s] >= 1 for s in channels), "missing fresh delta"
        for channel in channels:
            client.send("42" + json.dumps(["unwatch_waveform", channel]))
        client.send("41")
    finally:
        client.close()


def main():
    if not os.getenv("SEED_DEMO_PASSWORD"):
        raise SystemExit("SKIP demo account not configured")
    with requests.Session() as session:
        session.trust_env = False
        response = session.post(API + "/user/login",
                                json={"username": "demo_operator", "password": os.environ["SEED_DEMO_PASSWORD"].strip()},
                                timeout=10)
        if response.status_code != 200 or not response.json().get("status"):
            raise SystemExit(f"Demo account unavailable, HTTP {response.status_code}. No retry.")
        token = response.json()["data"]["access_token"]
        session.headers["Authorization"] = f"Bearer {token}"
        profile = read(session, "/user/me")
        enabled = [s for s in read(session, "/station/org") if s["enabled"]]
        visible = read(session, "/station/getall")["stations"]
        station_ids = {s["_id"] for s in visible} & set(profile.get("stations") or [])
        station_ids.difference_update(profile.get("disable_stations") or [])
        print("Trace visible", len(station_ids), "enabled", len(enabled), "role", profile.get("role"))
        channels = []
        end = datetime.now(timezone.utc)
        window = {"start_date": (end - timedelta(minutes=30)).isoformat(), "end_date": end.isoformat()}
        for s in enabled:
            assert s["_id"] in station_ids, "Station missing in Trace selection"
            channel = f"{s['network']}.{s['code']}.{s.get('location') or ''}.{s.get('sample_channel')}"
            counts = [len(read(session, "/" + stage + "/getbystation", station_id=s["_id"], **window))
                      for stage in ("pick", "arrival")]
            print(channel, s["status"], "age", s.get("sample_age_sec"), "picks/arrivals", counts)
            assert s["status"] == "online", "enabled station not fresh"
            channels.append(channel)
        assert channels, "no active stations"
        events = read(session, "/event/getall", page=1, total_per_page=100, **window)
        print("Events 30 min", len(events), flush=True)
        assert not any(row.get("source") == "sandbox" for row in events)
        for route in ("wspicking", "wsarrivalpick", "wscluster", "wsevent"):
            ws = Client.connect(WS + "/" + route + "?" + urlencode({"token": token}))
            try:
                assert json.loads(ws.receive(timeout=8))["status"] == "connected"
                print(route, "connected", flush=True)
            finally:
                ws.close()
        waveform(token, channels)
        print("Reconnecting to first channel", flush=True)
        waveform(token, channels[:1])
        print("PASS live delivery", flush=True)


if __name__ == "__main__":
    try:
        main()
    except AssertionError as exc:
        raise SystemExit("FAIL " + str(exc)) from None
    except Exception as exc:
        raise SystemExit("FAIL " + type(exc).__name__) from None
