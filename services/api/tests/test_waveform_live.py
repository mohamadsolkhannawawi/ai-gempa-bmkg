"""Trace must follow live samples, backfill markers and leave no dangling subscriptions."""
import asyncio
import json
import time
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, Mock

from bson import ObjectId

import controller_web_socket_redis as live
import auth
from auth.scope import scoped
from conftest import db
from repositories.pick_repository import pick_find_by_station_id_repository

CHANNEL = "AU.DPH..BHZ"


def packet(age, samples=None):
    end = datetime.now(timezone.utc) - timedelta(seconds=age)
    return json.dumps({
        "starttime": (end - timedelta(seconds=0.2)).isoformat(),
        "endtime": end.isoformat().replace("+00:00", "Z"),
        "waveform": samples or [1, 2],
        "expiration_timestamp": time.time() + 1800,
    })


def test_history_uses_sample_age_and_rejects_bad_packets(monkeypatch):
    raw = [packet(2), packet(5), packet(1801), packet(-60), packet(2, [float("nan")]), "bad"]
    monkeypatch.setattr(live.redis_client, "lrange", AsyncMock(return_value=raw))
    assert asyncio.run(live.fetch_valid_data(CHANNEL)) == [json.loads(raw[1]), json.loads(raw[0])]


class Stream:
    def __init__(self):
        self.queue = asyncio.Queue()
        self.closed = False

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        self.closed = True

    async def subscribe(self, channel):
        assert channel == CHANNEL

    async def listen(self):
        yield {"type": "subscribe"}
        while True:
            yield {"type": "message", "data": await self.queue.get()}


def test_history_then_push_per_station_and_cleanup(monkeypatch):
    async def scenario():
        stream = Stream()
        old, new = packet(10), packet(1)
        out = asyncio.Queue()

        async def emit(event, packets, to):
            await out.put((event, packets, to))

        monkeypatch.setattr(live.redis_client, "pubsub", lambda: stream)
        monkeypatch.setattr(live.redis_client, "lrange", AsyncMock(return_value=[old]))
        monkeypatch.setattr(live.sio, "emit", emit)
        monkeypatch.setattr(auth, "user_from_token", lambda _: {"role": "operator", "org_id": 1})
        monkeypatch.setattr(live, "station_keys", lambda _: {"AU.DPH"})
        await live.connect("a", {})
        await live.connect("b", {})
        await live.waveform("a", "XX.NO..BHZ")
        await live.waveform("a", "AU.DPH")
        assert not live.feeds

        await live.waveform("a", CHANNEL)
        assert await out.get() == (f"data-{CHANNEL}", [json.loads(old)], "a")
        await live.waveform("b", CHANNEL)
        assert await out.get() == (f"data-{CHANNEL}", [json.loads(old)], "b")
        await stream.queue.put(new)
        for sid in ("a", "b"):
            event, payload, target = await out.get()
            assert (event, payload) == (f"delta-{CHANNEL}", [json.loads(new)])
            if sid == "a":
                first_target = target
            else:
                assert {target, first_target} == {"a", "b"}
        await live.unwatch_waveform("a", CHANNEL)
        await live.disconnect("a")
        await stream.queue.put(new)
        assert await out.get() == (f"delta-{CHANNEL}", [json.loads(new)], "b")
        await live.disconnect("b")
        assert out.empty() and stream.closed and not live.feeds and not live.sessions

    asyncio.run(asyncio.wait_for(scenario(), timeout=3))


async def wait_until(check):
    while not check():
        await asyncio.sleep(0.005)


def test_membership_refresh_drops_revoked_station_but_keeps_other_tab(monkeypatch):
    async def scenario():
        stream = Stream()
        out = asyncio.Queue()
        org = ObjectId()
        station = db.station.insert_one({"network": "AU", "code": "DPH"}).inserted_id
        db.org_stations.insert_one({"station_id": station, "org_id": org, "enabled": True})
        users = iter([{"role": "operator", "org_id": org, "username": "unused"}, {"role": "superadmin"}])

        async def emit(event, packets, to):
            await out.put((event, to))

        monkeypatch.setattr(auth, "user_from_token", lambda _: next(users))
        monkeypatch.setattr(live, "ACCESS_REFRESH_SECONDS", 0.03)
        monkeypatch.setattr(live.redis_client, "pubsub", lambda: stream)
        monkeypatch.setattr(live.redis_client, "lrange", AsyncMock(return_value=[]))
        monkeypatch.setattr(live.sio, "emit", emit)
        await live.connect("operator", {})
        await live.connect("admin", {})
        try:
            assert live.sessions["operator"].identity == {"role": "operator", "org_id": org}
            for sid in ("operator", "admin"):
                await live.waveform(sid, CHANNEL)
                assert await out.get() == (f"data-{CHANNEL}", sid)
            db.org_stations.update_one({"org_id": org}, {"$set": {"enabled": False}})
            await wait_until(lambda: live.feeds[CHANNEL].members == {"admin"})
            await stream.queue.put(packet(1))
            assert await out.get() == (f"delta-{CHANNEL}", "admin")
            assert out.empty()
            db.org_stations.update_one({"org_id": org}, {"$set": {"enabled": True}})
            await live.waveform("operator", CHANNEL)
            assert await out.get() == (f"data-{CHANNEL}", "operator")
        finally:
            await live.disconnect("operator")
            await live.disconnect("admin")
        assert stream.closed and not live.feeds and not live.sessions

    asyncio.run(asyncio.wait_for(scenario(), timeout=3))


def test_subscription_changes_refresh_permissions_without_querying_on_each_packet(monkeypatch):
    async def scenario():
        stream = Stream()
        emit = AsyncMock()
        lookup = Mock(side_effect=[set(), {"AU.DPH"}, set()])
        monkeypatch.setattr(live, "station_keys", lookup)
        monkeypatch.setattr(auth, "user_from_token", lambda _: {"role": "operator", "org_id": 1})
        monkeypatch.setattr(live.redis_client, "pubsub", lambda: stream)
        monkeypatch.setattr(live.redis_client, "lrange", AsyncMock(return_value=[]))
        monkeypatch.setattr(live.sio, "emit", emit)
        await live.connect("a", {})
        try:
            await live.waveform("a", CHANNEL)
            await wait_until(lambda: not live.sessions["a"].channels)
            assert not live.feeds
            await live.waveform("a", CHANNEL)
            await live.waveform("a", "XX.NO..BHZ")
            await wait_until(lambda: emit.await_count == 1)
            assert set(live.feeds) == {CHANNEL}
            for _ in range(5):
                await stream.queue.put(packet(1))
            await wait_until(lambda: emit.await_count == 6)
            assert lookup.call_count == 2
            await live.waveform("a", CHANNEL)
            await wait_until(lambda: stream.closed)
            assert lookup.call_count == 3 and emit.await_count == 6 and not live.feeds
        finally:
            await live.disconnect("a")

    asyncio.run(asyncio.wait_for(scenario(), timeout=3))


def test_failed_permission_refresh_pauses_feed_and_rechecks_before_resuming(monkeypatch):
    async def scenario():
        first, second = Stream(), Stream()
        lookup = Mock(return_value={"AU.DPH"})
        emit = AsyncMock()
        monkeypatch.setattr(auth, "user_from_token", lambda _: {"role": "operator", "org_id": 1})
        monkeypatch.setattr(live, "ACCESS_REFRESH_SECONDS", 0.03)
        monkeypatch.setattr(live, "station_keys", lookup)
        monkeypatch.setattr(live.redis_client, "pubsub", Mock(side_effect=[first, second]))
        monkeypatch.setattr(live.redis_client, "lrange", AsyncMock(return_value=[]))
        monkeypatch.setattr(live.sio, "emit", emit)
        await live.connect("a", {})
        try:
            await live.waveform("a", CHANNEL)
            await wait_until(lambda: emit.await_count == 1)
            lookup.side_effect = ConnectionError("unavailable")
            await wait_until(lambda: first.closed)
            assert not live.feeds
            lookup.side_effect = None
            await wait_until(lambda: emit.await_count == 2)
            emit.assert_awaited_with(f"data-{CHANNEL}", [], to="a")
        finally:
            await live.disconnect("a")
        assert second.closed and not live.feeds and not live.sessions

    asyncio.run(asyncio.wait_for(scenario(), timeout=3))


def test_trace_returns_all_scoped_picks_inside_window():
    station = ObjectId()
    now = datetime(2026, 12, 15, 10)
    for minutes, source, org in [(1, "live", "a"), (2, "live", "a"), (35, "live", "a"),
                                 (1, "sandbox", "a"), (1, "live", "b")]:
        db.pick.insert_one({"station_id": station, "source": source, "org_ids": [org],
                            "timestamp": now - timedelta(minutes=minutes)})
    data = scoped(db, {"org_id": "a"})
    picks = pick_find_by_station_id_repository(
        data, str(station), "2026-12-15T09:30:00Z", "2026-12-15T10:00:00Z"
    )
    assert [p["timestamp"] for p in picks] == [now - timedelta(minutes=m) for m in (1, 2)]
    assert len(list(pick_find_by_station_id_repository(data, str(station), None, None))) == 1
