"""Station status on /station/org comes from one pipelined Redis round trip (PT-02 bottleneck)."""
import json
from datetime import datetime, timedelta, timezone

import pytest
from conftest import db, make_org, member

from routes import station_org_routes as routes

NOW = datetime(2026, 12, 15, 12, 0, 0, tzinfo=timezone.utc)


class FakePipe:
    def __init__(self, data, log):
        self.data, self.log, self.keys = data, log, []

    def lrange(self, key, start, end):
        assert (start, end) == (-routes.HEALTH_TAIL_SIZE, -1)
        self.keys.append(key)

    def execute(self):
        self.log.append(len(self.keys))
        results = []
        for key in self.keys:
            packets = self.data.get(key, [])
            results.append(packets[-routes.HEALTH_TAIL_SIZE:] if isinstance(packets, list) else [packets])
        return results


class FakeRedis:
    def __init__(self, data):
        self.data, self.executions = data, []

    def pipeline(self, transaction=True):
        return FakePipe(self.data, self.executions)


def entry(age, expires=1800):
    end = NOW - timedelta(seconds=age)
    return json.dumps({"endtime": end.isoformat().replace("+00:00", "Z"),
                       "expiration_timestamp": NOW.timestamp() + expires}).encode()


def test_statuses_in_one_round_trip(monkeypatch):
    monkeypatch.setattr(routes, "_now", lambda: NOW)
    fake = FakeRedis({
        "GE.A..BHZ_history": entry(3.5),
        "GE.B.00.BHZ_history": entry(100),
        "GE.B.00.BHN_history": entry(2),
        "GE.B.00.HHZ_history": entry(3),
    })
    monkeypatch.setattr(routes, "_redis", lambda: fake)
    stations = [
        {"network": "GE", "code": "A", "channel": ["BHZ", "BHN"]},
        {"network": "GE", "code": "B", "location": "00", "channel": ["BHN", "HHZ", "BHZ"]},
        {"network": "GE", "code": "C", "channel": ["BHZ"]},
    ]
    results = routes._waveform_statuses(stations)
    assert [r["status"] for r in results] == ["online", "late", "offline"]
    assert results[0]["last_sample_at"] == "2026-12-15T11:59:56.500000Z"
    assert results[0]["sample_age_sec"] == 3.5
    assert results[1]["sample_channel"] == "BHZ"
    assert "last_sample_at" not in results[2]
    assert fake.executions == [3]


@pytest.mark.parametrize("raw, expected", [
    (entry(60), "online"),
    (entry(61), "late"),
    (entry(300), "late"),
    (entry(301), "offline"),
    (entry(86400), "offline"),  # a newly received old sample can still have a valid TTL
    (entry(4, expires=-1), "offline"),
    (entry(-90), "unknown"),
    (b'{"expiration_timestamp": 9999999999}', "unknown"),
    (b'{"endtime":"not-a-time"}', "unknown"),
    (b'null', "unknown"),
])
def test_sample_time_not_ingest_time(monkeypatch, raw, expected):
    monkeypatch.setattr(routes, "_now", lambda: NOW)
    monkeypatch.setattr(routes, "_redis", lambda: FakeRedis({"GE.A..SHZ_history": raw}))
    result, = routes._waveform_statuses([{"network": "GE", "code": "A", "channel": ["SHZ"]}])
    assert result["status"] == expected


def test_newest_valid_sample_in_bounded_tail_wins_over_backfill(monkeypatch):
    monkeypatch.setattr(routes, "_now", lambda: NOW)
    fake = FakeRedis({
        "GE.A..BHZ_history": [entry(3), entry(150), entry(1, expires=-1), entry(-80), b"bad"],
        "GE.B..BHZ_history": [entry(1)] + [entry(100)] * routes.HEALTH_TAIL_SIZE,
        "GE.C..BHZ_history": [entry(2, expires=-1), b"bad"],
    })
    monkeypatch.setattr(routes, "_redis", lambda: fake)
    stations = [{"network": "GE", "code": code, "channel": ["BHZ"]} for code in "ABC"]
    a, b, c = routes._waveform_statuses(stations)
    assert a["status"] == "online" and a["sample_age_sec"] == 3
    assert b["status"] == "late" and b["sample_age_sec"] == 100
    assert c == {"status": "offline"}
    assert fake.executions == [3]


def test_only_org_enabled_stations_report_sample_times(client, monkeypatch):
    org = make_org()
    headers = member(client, org, "viewer", "viewer")
    for code, enabled in (("A", True), ("B", False)):
        sid = db.station.insert_one({"network": "GE", "code": code, "channel": ["HHZ"]}).inserted_id
        db.org_stations.insert_one({"station_id": sid, "org_id": org["_id"], "enabled": enabled})
    fake = FakeRedis({"GE.A..HHZ_history": entry(12), "GE.B..HHZ_history": entry(3)})
    monkeypatch.setattr(routes, "_now", lambda: NOW)
    monkeypatch.setattr(routes, "_redis", lambda: fake)
    a, b = client.get("/api/v1/station/org", headers=headers).json()["data"]
    assert a["status"] == "online" and a["sample_age_sec"] == 12
    assert b["status"] == "unknown" and "last_sample_at" not in b
    assert fake.executions == [1]


def test_redis_down_gives_unknown(monkeypatch):
    def broken():
        raise ConnectionError("down")

    monkeypatch.setattr(routes, "_redis", broken)
    assert routes._waveform_statuses([{"network": "GE", "code": "A", "channel": ["BHZ"]}]) == [{"status": "unknown"}]
