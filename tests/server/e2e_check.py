#!/usr/bin/env python3
"""End-to-end checks for a running Seisra stack (F0.14, F3.11, PRD §10).

Runs inside the `api` container (it has pymongo and ObsPy):
    docker compose cp tests/server/e2e_check.py api:/app/e2e_check.py
    docker compose exec -T api python3 /app/e2e_check.py [--mseed /path/event.mseed --stations /path/stations.csv]

By default it uploads /app/e2e_sample.zip (samples/palu-2018-mseed.zip, copied by run_server_tests.sh).
Without that file and without --mseed it downloads the Palu earthquake from GEOFON (needs internet).
It creates its own organizations (prefix `e2e-`), so live data of other organizations is untouched.
Exit code 0 = every check passed."""
import argparse
import csv
import io
import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid
import zipfile

sys.path.insert(0, "/app")

API = os.getenv("E2E_API", "http://localhost:8003/api/v1")
RESULTS = []


def check(name, condition, detail=""):
    RESULTS.append((name, bool(condition), detail))
    print(("PASS " if condition else "FAIL ") + name + (f"  ({detail})" if detail and not condition else ""))
    return condition


def call(method, path, token=None, body=None, raw=None, content_type=None):
    data, headers = None, {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if body is not None:
        data, headers["Content-Type"] = json.dumps(body).encode(), "application/json"
    if raw is not None:
        data, headers["Content-Type"] = raw, content_type
    request = urllib.request.Request(API + path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return response.status, json.loads(response.read() or b"null")
    except urllib.error.HTTPError as err:
        payload = err.read()
        try:
            return err.code, json.loads(payload)
        except ValueError:
            return err.code, {"raw": payload[:300].decode(errors="replace")}


def login(username, password):
    status, body = call("POST", "/user/login", body={"username": username, "password": password})
    if status != 200 or not body.get("status"):
        raise SystemExit(f"login failed for {username}: {body}")
    return body["data"]["access_token"]


def multipart(filename, content):
    boundary = uuid.uuid4().hex
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{filename}\"\r\n"
            f"Content-Type: application/octet-stream\r\n\r\n").encode() + content + f"\r\n--{boundary}--\r\n".encode()
    return body, f"multipart/form-data; boundary={boundary}"


# ------------------------------------------------------------------ test data


def fetch_event():
    """A real event: the 2018-09-28 Palu earthquake, GE/IA broadband stations within 6 degrees."""
    from obspy import Stream, UTCDateTime
    from obspy.clients.fdsn import Client

    origin = UTCDateTime("2018-09-28T10:02:43")
    client = Client("GEOFON", timeout=60)
    inventory = client.get_stations(latitude=-0.18, longitude=119.84, maxradius=6, channel="BH?",
                                    starttime=origin, endtime=origin + 300, level="station")
    stream, rows = Stream(), []
    for network in inventory:
        for station in network:
            if len(rows) >= 5:
                break
            try:
                st = client.get_waveforms(network.code, station.code, "*", "BH?", origin - 30, origin + 150)
            except Exception:
                continue
            if len({tr.stats.channel[-1] for tr in st}) < 3:
                continue
            stream += st
            rows.append([station.code, station.site.name or station.code, network.code, "['BHZ','BHN','BHE']",
                         station.longitude, station.latitude, station.elevation, "", "", ""])
    if len(rows) < 3:
        raise SystemExit("could not download 3 stations with 3 components; pass --mseed and --stations instead")
    buffer = io.BytesIO()
    stream.write(buffer, format="MSEED")
    # csv module: GEOFON site names contain commas ("Bukit Kototabang, Indonesia")
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["code", "name", "network", "channel", "longitude", "latitude", "elevation", "location",
                     "server_seedlink", "server_fdsn"])
    writer.writerows(rows)
    return buffer.getvalue(), out.getvalue()


def zip_upload(mseed_bytes, stations_csv):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        archive.writestr("event.mseed", mseed_bytes)
        archive.writestr("stations.csv", stations_csv)
    return out.getvalue()


# ------------------------------------------------------------------ helpers


def spec(**tiers):
    return {s: ({"enabled": True, "tier": tiers[s]} if s in tiers else {"enabled": False})
            for s in ("p_pick", "phase_arrival", "association", "locmag")}


def preset(tier):
    return spec(p_pick=tier, phase_arrival=tier, association=tier, locmag=tier)


def wait_run(token, run_id, timeout=1800, queue_cap=4 * 3600):
    """Wait until the run is done or failed. The runner works through runs one at a time, so time
    spent queued behind other runs does not count against `timeout`; it only counts once the run
    is running (queue_cap bounds the whole wait)."""
    start = time.time()
    deadline = None
    while time.time() - start < queue_cap:
        status, body = call("GET", f"/runs/{run_id}", token)
        state = (body or {}).get("data", {}).get("status") if isinstance(body, dict) else None
        if state in ("done", "failed"):
            return body["data"]
        if state != "queued" and deadline is None:
            deadline = time.time() + timeout
        if deadline is not None and time.time() > deadline:
            break
        time.sleep(10)
    return {"status": "timeout"}


def need(status, body, what):
    """Stop with the HTTP answer instead of a KeyError when a setup call fails."""
    if status != 200 or not isinstance(body, dict) or body.get("data") is None:
        raise SystemExit(f"{what} failed: HTTP {status} {body}\n"
                         "HTTP 404 here usually means the api container still runs the old image: "
                         "docker compose --profile all build && docker compose --profile all up -d")
    return body["data"]


def make_org(admin, name, plan="pro"):
    org_id = need(*call("POST", "/admin/orgs", admin, {"name": name}), "create organization")["_id"]
    call("PUT", f"/admin/orgs/{org_id}", admin, {"plan_id": plan})
    return org_id


def make_member(admin, org_id, role):
    username = f"e2e{role.replace('_', '')}{uuid.uuid4().hex[:6]}"
    password = uuid.uuid4().hex
    status, body = call("POST", "/user/register", admin, {"username": username, "password": password, "region": "Indonesia",
                                                          "org_id": org_id, "role": role})
    if status != 200:
        raise SystemExit(f"register {role} failed: HTTP {status} {body}")
    return login(username, password)


# ------------------------------------------------------------------ checks


def differentiation(org_admin, upload_id):
    """F3.11 / PRD §10.2: the same file through four pipelines gives measurably different results."""
    configs = {
        "hemat": preset("low"),
        "standard": preset("medium"),
        "presisi": preset("high"),
        "ekstra": preset("extra_high"),
        "custom": spec(p_pick="medium", association="medium"),
    }
    runs = {}
    for name, the_spec in configs.items():
        status, body = call("POST", "/runs", org_admin, {"source_type": "upload", "inputs": {"upload_id": upload_id},
                                                         "spec": the_spec, "label": f"e2e-{name}"})
        if not check(f"run {name} accepted", status == 200, body):
            return
        runs[name] = body["data"][0]["run_id"]
    results = {}
    for name, run_id in runs.items():
        run = wait_run(org_admin, run_id)
        check(f"run {name} finished", run.get("status") == "done", run.get("error") or run.get("status"))
        _, body = call("GET", f"/runs/{run_id}/results", org_admin)
        results[name] = body.get("data", {})
        counts = {k: len(v) for k, v in results[name].items()}
        print(f"     {name}: {counts}, credits {run.get('credits_charged')}")
        progress = run.get("progress") or {}
        print(f"     {name}: run {run_id}, traces {progress.get('traces')}, published {progress.get('published')}, "
              f"empty {progress.get('empty')}, tier_status {run.get('tier_status')}")

    def docs(name, kind):
        return results.get(name, {}).get(kind, [])

    def every(items, ok):
        """all() that fails on an empty list, so a tier field check needs real output."""
        return bool(items) and all(ok(x) for x in items)

    # compliance: every result carries the run's own tiers
    for name, the_spec in configs.items():
        expected = {s: e["tier"] for s, e in the_spec.items() if e["enabled"]}
        bad = [d for kind in ("pick", "arrival", "cluster", "event") for d in docs(name, kind)
               if any(expected.get(s) != t for s, t in d.get("execution_meta", {}).get("tiers", {}).items())]
        check(f"{name}: execution_meta tiers match the chosen pipeline", not bad, f"{len(bad)} mismatching documents")

    check("hemat: no S arrivals (Phase Arrival low = P only)",
          not [a for a in docs("hemat", "arrival") if a.get("phase_type") == "S"])
    check("custom: no arrivals and no events (stages off)", not docs("custom", "arrival") and not docs("custom", "event"))
    check("hemat: events have fixed depth", every(docs("hemat", "event"), lambda e: e.get("depth_fixed")))
    check("presisi: events report erh_km", every(docs("presisi", "event"), lambda e: "erh_km" in e))
    check("standard: no uncertainty fields on events", every(docs("standard", "event"), lambda e: "erh_km" not in e))
    check("medium picks report SNR, low picks do not",
          all("snr_db" not in p for p in docs("hemat", "pick")) and any("snr_db" in p for p in docs("standard", "pick")))
    pick_counts = {n: len(docs(n, "pick")) for n in configs}
    check("pick counts differ between low and medium", pick_counts["hemat"] != pick_counts["standard"], pick_counts)
    for name in ("standard", "presisi", "ekstra"):
        check(f"{name} produced at least one event", len(docs(name, "event")) > 0, "no event: check the AI logs")

    # PRD D10: no made-up output. A tier field is either computed or listed in execution_meta.unavailable,
    # and a stage that produced nothing says why in the run's progress.empty.
    def meta(d):
        return d.get("execution_meta", {})

    def reported(name, kind, stage, field):
        return every(docs(name, kind), lambda d: field in d or field in meta(d).get("unavailable", {}).get(stage, {}))

    for name, the_spec in configs.items():
        run = wait_run(org_admin, runs[name])
        empty = (run.get("progress") or {}).get("empty") or {}
        for kind, stage in (("pick", "p_pick"), ("arrival", "phase_arrival"), ("cluster", "association"), ("event", "locmag")):
            if the_spec[stage]["enabled"]:
                check(f"{name}: {stage} has output or a reason", docs(name, kind) or stage in empty, empty)
        all_docs = [d for kind in ("pick", "arrival", "cluster", "event") for d in docs(name, kind)]
        check(f"{name}: nothing simulated or scenario", not [d for d in all_docs if "simulated" in meta(d) or meta(d).get("scenario") or d.get("scenario")])
        check(f"{name}: worker results carry latency_ms", all(meta(d).get("latency_ms", {}).get("p_pick") is not None for d in docs(name, "pick")))
    check("presisi: picks report confidence and pick_quality",
          reported("presisi", "pick", "p_pick", "confidence") and reported("presisi", "pick", "p_pick", "pick_quality"))
    check("ekstra: picks report uncertainty_sec (or why not)", reported("ekstra", "pick", "p_pick", "uncertainty_sec"))
    check("ekstra: events report an error ellipse (or why not)", reported("ekstra", "event", "locmag", "error_ellipse"))
    check("ekstra: clusters report association_score", reported("ekstra", "cluster", "association", "association_score"))
    run_id = runs.get("standard")
    if run_id:
        status, body = call("GET", f"/runs/{run_id}/waveform", org_admin)
        traces = (body or {}).get("data") or []
        check("run waveform answers with Z traces", status == 200 and traces and all("Z" in t["components"] for t in traces), status)


def credits_and_fallback(admin, org_id, org_admin):
    """PRD §10.4: credits exhausted -> fallback lane, top-up -> back to the chosen pipeline."""
    from bson import ObjectId

    from configuration.database import get_db
    from jobs.run import credit_guard
    from services import billing_service

    db = get_db()
    oid = ObjectId(org_id)
    # a live lane exists only for organizations with enabled stations (lane_service.desired_lanes)
    catalog = need(*call("GET", "/station/catalog?limit=2", org_admin), "station catalog")["stations"]
    for station in catalog:
        status, body = call("PUT", f"/station/org/{station['_id']}", org_admin, {"enabled": True})
        check(f"enable station {station.get('code')} for the organization", status == 200, body)
    left = billing_service.balance(db, oid)["left"]
    billing_service.charge(db, oid, left + 1000, "live", ref="e2e-drain")
    credit_guard(db)
    lane = db.pipeline_lanes.find_one({"org_ids": oid})
    check("exhausted organization runs on a fallback lane", lane is not None and lane.get("degraded") is not None, lane)
    status, body = call("GET", "/user/me", org_admin)
    check("/user/me reports credits exhausted", body["data"]["credits"]["exhausted"] is True)
    status, body = call("POST", "/billing/quote", org_admin, {"topup_credits": 100000})
    _, invoice = call("POST", "/billing/checkout", org_admin, {"quote_id": body["data"]["quote_id"]})
    call("POST", f"/billing/invoices/{invoice['data']['_id']}/mark", admin, {"status": "paid"})
    credit_guard(db)
    lane = db.pipeline_lanes.find_one({"org_ids": oid})
    check("top-up restores the chosen pipeline", lane is not None and lane.get("degraded") is None, lane)


def isolation(admin, org_a_admin, upload_id):
    """PRD §10.5 and RBAC: another organization sees nothing; a viewer changes nothing."""
    org_b = make_org(admin, f"e2e-B-{uuid.uuid4().hex[:4]}", plan="basic")
    viewer_b = make_member(admin, org_b, "viewer")
    _, runs = call("GET", "/runs", org_a_admin)
    some_run = (runs.get("data") or [{}])[0].get("run_id")
    if some_run:
        status, _ = call("GET", f"/runs/{some_run}", viewer_b)
        check("other organization cannot open a run", status in (403, 404), status)
    status, _ = call("POST", "/pipeline/apply", viewer_b, {"mode": "default"})
    check("viewer cannot change the pipeline", status == 403, status)
    status, _ = call("GET", "/user/me")
    check("API without token answers 401", status == 401, status)


# GEOFON stations of the Palu 2018 sample (samples/palu-2018-mseed.zip, stations.csv), used for the
# Workbench FDSN source. "GFZ" is the ObsPy short name the seeded catalog also uses.
PALU_ORIGIN = ("2018-09-28T10:02:45Z", -0.2559, 119.8462, 7.5)
PALU_STATIONS = [("BKB", -1.1073, 116.9048), ("LUWI", -1.0418, 122.7717), ("SANI", -2.0496, 125.9881),
                 ("TNTI", 0.7718, 127.3667), ("TOLI2", 1.11119, 120.78174)]


def distance_km(lat1, lon1, lat2, lon2):
    import math

    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(a))


def other_sources(org_admin, admin=None):
    """FT-WB-02 (FDSN range from GEOFON), FT-WB-03 (live snapshot) and FT-LIVE-01 (live stations online)."""
    station_ids, created, problems = [], [], []
    for code, lat, lon in PALU_STATIONS:
        # Use the shared catalog station when it exists (the seeded catalog carries GE stations
        # with server_fdsn GFZ); otherwise add it for the organization.
        _, found = call("GET", f"/station/catalog?network=GE&q={code}&limit=50", org_admin)
        match = [s for s in ((found or {}).get("data") or {}).get("stations", []) if s.get("code") == code]
        if match:
            sid = match[0]["_id"]
            status, body = 200, None
            if not match[0].get("server_fdsn") and match[0].get("owner_org_id"):
                # added by the Palu upload (stations.csv): no FDSN server or channels yet
                status, body = call("PUT", f"/station/{sid}", org_admin, {"server_fdsn": "GFZ", "channel": ["BHZ", "BHN", "BHE"]})
            if status == 200:
                status, body = call("PUT", f"/station/org/{sid}", org_admin, {"enabled": True})
        else:
            status, body = call("POST", "/station", org_admin, {"network": "GE", "code": code, "name": f"GE.{code} (uji e2e)",
                                                                 "channel": ["BHZ", "BHN", "BHE"], "latitude": lat,
                                                                 "longitude": lon, "server_fdsn": "GFZ"})
            sid = (body or {}).get("data", {}).get("_id") if status == 200 else None
            if sid:
                created.append(sid)
        if status == 200 and sid:
            station_ids.append(sid)
        else:
            problems.append(f"GE.{code}: HTTP {status} {(body or {}).get('message')}")
    check("FT-WB-02 five GEOFON stations added for the organization", len(station_ids) == len(PALU_STATIONS), problems)
    origin, lat0, lon0, mag0 = PALU_ORIGIN
    start, end = "2018-09-28T10:01:45Z", "2018-09-28T10:07:45Z"  # origin -60 s .. +300 s
    status, body = call("POST", "/runs", org_admin, {"source_type": "fdsn", "label": "e2e-fdsn-geofon",
                                                     "inputs": {"stations": station_ids, "server": "station", "start": start, "end": end},
                                                     "spec": preset("high")})
    if check("FT-WB-02 FDSN run accepted (GEOFON, Palu 2018, -60 s .. +300 s)", status == 200, body):
        run_id = body["data"][0]["run_id"]
        run = wait_run(org_admin, run_id)
        check("FT-WB-02 FDSN run finished", run.get("status") == "done", run.get("error") or run.get("status"))
        _, res = call("GET", f"/runs/{run_id}/results", org_admin)
        data = (res or {}).get("data", {})
        print(f"     fdsn: { {k: len(v) for k, v in data.items()} }, credits {run.get('credits_charged')}")
        check("FT-WB-02 FDSN run produced picks from the downloaded waveforms", len(data.get("pick", [])) > 0,
              (run.get("progress") or {}).get("empty"))
        for event in data.get("event", []):
            try:
                km = distance_km(lat0, lon0, float(event["latitude"]), float(event["longitude"]))
                print(f"INFO FT-WB-02 event vs USGS us1000h3p4: {km:.1f} km from the catalog epicentre, "
                      f"magnitude {event.get('magnitude', event.get('mag', 'n/a'))} vs {mag0}, depth {event.get('depth')} km")
            except (KeyError, TypeError, ValueError):
                pass
    for sid in station_ids:  # leave nothing enabled for live ingest
        call("PUT", f"/station/org/{sid}", org_admin, {"enabled": False})

    # Live: enable catalog stations, keep the ones the seedlink service reports online.
    # Prefer stations the platform already sees online (superadmin view), so stations that only
    # exist for FDSN (the GEOFON Palu set above) do not fill the 10 slots.
    online_ids = set()
    if admin:
        _, live = call("GET", "/station/getallbystatus?station_status=online", admin)
        online_ids = {s.get("_id") for s in ((live or {}).get("data") or []) if isinstance(s, dict)}
    print(f"     platform stations online now: {len(online_ids)}")
    _, catalog = call("GET", "/station/catalog?limit=200", org_admin)
    stations = (catalog or {}).get("data", {}).get("stations", [])
    stations.sort(key=lambda st: st.get("_id") not in online_ids)
    enabled = []
    for station in stations:
        if len(enabled) >= 10:
            break
        status, _ = call("PUT", f"/station/org/{station['_id']}", org_admin, {"enabled": True})
        if status == 200:
            enabled.append(station["_id"])
    _, org = call("GET", "/station/org", org_admin)
    online = [s["_id"] for s in (org or {}).get("data", []) if s.get("status") == "online"]
    check("FT-LIVE-01 at least one live station is online (waveform within its expiry)", bool(online),
          f"{len(enabled)} checked, none online")
    if online:
        status, body = call("POST", "/runs", org_admin, {"source_type": "snapshot", "label": "e2e-snapshot",
                                                         "inputs": {"stations": online[:3], "minutes": 5}, "spec": preset("medium")})
        if check("FT-WB-03 snapshot run accepted (last 5 minutes, live stations)", status == 200, body):
            run = wait_run(org_admin, body["data"][0]["run_id"])
            check("FT-WB-03 snapshot run finished (results or a reason per stage)", run.get("status") == "done",
                  run.get("error") or run.get("status"))
    for sid in enabled:
        call("PUT", f"/station/org/{sid}", org_admin, {"enabled": False})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--zip", default="/app/e2e_sample.zip",
                        help="upload package; run_server_tests.sh copies samples/palu-2018-mseed.zip here")
    parser.add_argument("--mseed")
    parser.add_argument("--stations")
    parser.add_argument("--skip-sources", action="store_true", help="skip the FDSN, snapshot and live checks")
    args = parser.parse_args()
    admin = login(os.environ["INITIAL_ADMIN_USERNAME"], os.environ["INITIAL_ADMIN_PASSWORD"])
    check("API answers and admin can log in", bool(admin))

    if args.mseed:
        mseed = open(args.mseed, "rb").read()
        stations_csv = open(args.stations, encoding="utf-8").read() if args.stations else ""
        package = zip_upload(mseed, stations_csv)
    elif os.path.exists(args.zip):
        package = open(args.zip, "rb").read()
    else:
        package = zip_upload(*fetch_event())
    org_a = make_org(admin, f"e2e-A-{uuid.uuid4().hex[:4]}")
    org_a_admin = make_member(admin, org_a, "org_admin")

    body, content_type = multipart("event.zip", package)
    status, upload = call("POST", "/runs/upload", org_a_admin, raw=body, content_type=content_type)
    if not check("upload accepted", status == 200, upload):
        return finish()
    upload_id = upload["data"]["upload_id"]
    check("upload stations are known (stations.csv)", not upload["data"]["unknown_stations"], upload["data"]["unknown_stations"])

    status, est = call("POST", "/runs/estimate", org_a_admin, {"source_type": "upload", "inputs": {"upload_id": upload_id},
                                                                "specs": [preset("low"), preset("medium")]})
    if check("estimate answers", status == 200, est):
        low, medium = est["data"]["runs"]
        check("medium costs twice low (weights 1 vs 2)", abs(medium["credits"] - 2 * low["credits"]) < 0.01, est["data"])

    differentiation(org_a_admin, upload_id)
    credits_and_fallback(admin, org_a, org_a_admin)
    isolation(admin, org_a_admin, upload_id)
    if not args.skip_sources:
        other_sources(org_a_admin, admin)
    return finish()


def finish():
    failed = [r for r in RESULTS if not r[1]]
    print(f"\n{len(RESULTS) - len(failed)} passed, {len(failed)} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
