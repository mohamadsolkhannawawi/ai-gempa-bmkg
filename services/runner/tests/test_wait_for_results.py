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
    record = SimpleNamespace(partition=0, offset=41)
    lag = iter([False, False, True])
    counts = iter([{"pick": 2}, {"pick": 5}, {"pick": 5}])
    sleeps = []
    monkeypatch.setattr(runner, "consumed", lambda r: next(lag))
    monkeypatch.setattr(runner, "result_counts", lambda run_id: next(counts))
    monkeypatch.setattr(runner.time, "sleep", sleeps.append)
    runner.wait_for_results("run_x", record)
    assert sleeps == [5, 5, runner.SETTLE_SEC, runner.QUIET_SEC, runner.QUIET_SEC]


def test_committed_offset_must_pass_the_last_message(monkeypatch):
    class Admin:
        def __init__(self, **_):
            pass

        def list_consumer_group_offsets(self, group):
            return {runner.TopicPartition(runner.WAVEFORM_TOPIC, 0): SimpleNamespace(offset=42)}

        def close(self):
            pass

    monkeypatch.setattr(runner, "KafkaAdminClient", Admin)
    assert runner.consumed(SimpleNamespace(partition=0, offset=41))
    assert not runner.consumed(SimpleNamespace(partition=0, offset=42))
    assert not runner.consumed(SimpleNamespace(partition=1, offset=0))
