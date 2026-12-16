"""A run is counted only after P-Pick consumed its last waveform and results stopped changing."""
import os
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "services" / "runner"), str(ROOT / "ai" / "shared")]
os.environ.setdefault("database_name", "test")

import runner  # noqa: E402


def test_waits_for_the_consumer_then_for_counts_to_settle(monkeypatch):
    lag = iter([False, False, True])
    counts = iter([{"pick": 2}, {"pick": 5}, {"pick": 5}])
    sleeps = []
    monkeypatch.setattr(runner, "consumed", lambda last: next(lag))
    monkeypatch.setattr(runner, "result_counts", lambda run_id: next(counts))
    monkeypatch.setattr(runner.time, "sleep", sleeps.append)
    runner.wait_for_results("run_x", {0: 41})
    assert sleeps == [5, 5, runner.SETTLE_SEC, runner.QUIET_SEC, runner.QUIET_SEC]


def test_committed_offset_must_pass_the_last_message_on_every_partition(monkeypatch):
    class Admin:
        def __init__(self, **_):
            pass

        def list_consumer_group_offsets(self, group):
            return {runner.TopicPartition(runner.WAVEFORM_TOPIC, 0): SimpleNamespace(offset=42),
                    runner.TopicPartition(runner.WAVEFORM_TOPIC, 1): SimpleNamespace(offset=7),
                    runner.TopicPartition("other_topic", 2): SimpleNamespace(offset=99)}

        def close(self):
            pass

    monkeypatch.setattr(runner, "KafkaAdminClient", Admin)
    assert runner.consumed({0: 41, 1: 6})
    assert not runner.consumed({0: 41, 1: 7})
    assert not runner.consumed({0: 42})
    assert not runner.consumed({2: 0})


def test_publish_keys_waveform_by_station_and_reports_last_offset_per_partition(monkeypatch):
    import json

    sent = []
    stations = []

    class Producer:
        def send(self, topic, value, key=None):
            sent.append((topic, key))
            stations.append(json.loads(value).get("station_id"))
            meta = SimpleNamespace(partition=0 if key == b"GE.BKB" else 1, offset=len(sent))
            return SimpleNamespace(get=lambda timeout: meta)

        def flush(self):
            pass

    msg = lambda sta: {"network": "GE", "station": sta}  # noqa: E731
    monkeypatch.setattr(runner, "producer", Producer(), raising=False)
    monkeypatch.setattr(runner, "db", SimpleNamespace(analysis_runs=SimpleNamespace(update_one=lambda *a: None)))
    monkeypatch.setattr(runner, "context", lambda run: {})
    monkeypatch.setattr(runner, "chunks", lambda s: [(0, msg("BKB")), (1, msg("LUWI")), (2, msg("BKB"))])
    monkeypatch.setattr(runner, "external_picks", lambda *a: [])
    monkeypatch.setattr(runner, "external_clusters", lambda *a: [])
    monkeypatch.setattr(runner, "SPEEDUP", 1e9)
    inputs = {"stations": [{"network": "GE", "code": "BKB", "station_id": "selected"}]}
    assert runner.publish({"_id": 1, "inputs": inputs}, None) == {0: 3, 1: 2}
    assert stations == ["selected", None, "selected"]
    assert [k for _, k in sent] == [b"GE.BKB", b"GE.LUWI", b"GE.BKB"]


def test_processed_station_hours_counts_present_waveform_once_per_station():
    import numpy as np
    from obspy import Stream, Trace

    def trace(code, channel, seconds):
        return Trace(np.zeros(seconds * 20, dtype="float32"),
                     header={"network": "IA", "station": code, "channel": channel, "sampling_rate": 20})

    # A: three channels of one hour; B: two pieces of 15 minutes around a gap
    stream = Stream([trace("A", c, 3600) for c in ("BHZ", "BHN", "BHE")] + [trace("B", "BHZ", 900), trace("B", "BHZ", 900)])
    assert runner.processed_station_hours(stream) == 1.5
