"""Station status on /station/org comes from one pipelined Redis round trip (PT-02 bottleneck)."""
import json
import time

from routes import station_org_routes as routes


class FakePipe:
    def __init__(self, data, log):
        self.data, self.log, self.keys = data, log, []

    def lindex(self, key, index):
        self.keys.append(key)

    def execute(self):
        self.log.append(len(self.keys))
        return [self.data.get(k) for k in self.keys]


class FakeRedis:
    def __init__(self, data):
        self.data, self.executions = data, []

    def pipeline(self, transaction=True):
        return FakePipe(self.data, self.executions)


def entry(expires):
    return json.dumps({"expiration_timestamp": expires}).encode()


def test_statuses_in_one_round_trip(monkeypatch):
    now = time.time()
    fake = FakeRedis({
        "GE.A..BHZ_history": entry(now + 60),
        "GE.B..BHZ_history": entry(now - 60),
        "GE.B..BHN_history": entry(now - 30),
    })
    monkeypatch.setattr(routes, "_redis", lambda: fake)
    stations = [
        {"network": "GE", "code": "A", "channel": ["BHZ", "BHN"]},
        {"network": "GE", "code": "B", "channel": ["BHZ", "BHN"]},
        {"network": "GE", "code": "C", "channel": ["BHZ"]},
    ]
    assert routes._waveform_statuses(stations) == ["online", "late", "offline"]
    assert fake.executions == [5]


def test_redis_down_gives_unknown(monkeypatch):
    def broken():
        raise ConnectionError("down")

    monkeypatch.setattr(routes, "_redis", broken)
    assert routes._waveform_statuses([{"network": "GE", "code": "A", "channel": ["BHZ"]}]) == ["unknown"]
