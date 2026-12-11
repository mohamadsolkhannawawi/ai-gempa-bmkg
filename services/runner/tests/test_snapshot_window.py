"""Snapshot source: the archiver lags up to 15 minutes, so a snapshot ends at the newest archived sample."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "services" / "runner"), str(ROOT / "ai" / "shared")]
os.environ.setdefault("database_name", "test")

import numpy as np  # noqa: E402
from obspy import Stream, Trace, UTCDateTime  # noqa: E402

from runner import snapshot_window  # noqa: E402


def trace(station, start, seconds, rate=20):
    return Trace(np.zeros(int(seconds * rate)), header={"network": "GE", "station": station, "channel": "BHZ",
                                                        "sampling_rate": rate, "starttime": start})


def test_snapshot_ends_at_the_newest_archived_sample():
    t0 = UTCDateTime("2026-12-11T08:00:00")
    stream = Stream([trace("AAA", t0, 1200), trace("BBB", t0, 800)])  # archive lags behind "now"
    window = snapshot_window(stream, 5)
    end = t0 + 1200 - 0.05
    assert window == {"start": str(end - 300), "end": str(end)}
    assert [tr.stats.station for tr in stream] == ["AAA"]  # BBB has nothing in the last 5 archived minutes
    assert abs((stream[0].stats.endtime - stream[0].stats.starttime) - 300) < 0.1


def test_empty_snapshot_has_no_window():
    assert snapshot_window(Stream(), 5) is None
