"""Archive contract at the Redis/miniSEED boundary, without running infrastructure."""
import json
import sys
from contextlib import nullcontext
from pathlib import Path

import numpy as np
import pytest
from obspy import Trace, UTCDateTime, read

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from archiving_app_replica import archive_channel, owns_key  # noqa: E402


KEY = "ori_AU.TEST..BHZ"


def packet(start, values):
    return json.dumps({
        "network": "AU", "station": "TEST", "location": "", "channel": "BHZ",
        "starttime": str(UTCDateTime(start)), "waveform": list(values), "sampling_rate": 4,
    })


class Buffer:
    def __init__(self, *packets):
        self.rows = list(packets)
        self.incoming = []

    def lrange(self, key, start, end):
        assert key == KEY
        batch = self.rows[start:end + 1] if end != -1 else self.rows[start:]
        self.rows.extend(self.incoming)
        self.incoming = []
        return batch

    def ltrim(self, key, count, end):
        assert key == KEY and end == -1
        self.rows = self.rows[count:]

    def pipeline(self):
        return nullcontext(self)

    def watch(self, key):
        assert key == KEY

    def lindex(self, key, index):
        return self.rows[index] if index < len(self.rows) else None

    def multi(self):
        pass

    def execute(self):
        pass


def archive_path(root, year, day):
    return root / str(year) / "AU" / "TEST" / "BHZ.D" / f"AU.TEST..BHZ.D.{year}.{day}.mseed"


def samples(path):
    return read(str(path), format="MSEED")


def test_date_comes_from_samples_and_splits_at_midnight(tmp_path):
    raw = Buffer(packet("2024-12-31T23:59:59.500Z", range(6)))
    archive_channel(raw, KEY, tmp_path)
    assert raw.rows == []
    dec = samples(archive_path(tmp_path, 2024, 366))
    jan = samples(archive_path(tmp_path, 2025, 1))
    assert dec[0].data.tolist() == [0, 1]
    assert jan[0].data.tolist() == [2, 3, 4, 5]
    assert jan[0].stats.starttime == UTCDateTime("2025-01-01")


def test_no_repeat_write_and_concurrent_append_is_not_trimmed(tmp_path):
    first = packet("2026-12-15", [1, 2, 3, 4])
    second = packet("2026-12-15T00:00:01", [5, 6])
    raw = Buffer(first)
    raw.incoming = [second]
    archive_channel(raw, KEY, tmp_path)
    assert raw.rows == [second]
    archive_channel(raw, KEY, tmp_path)
    path = archive_path(tmp_path, 2026, 349)
    assert samples(path)[0].data.tolist() == [1, 2, 3, 4, 5, 6]
    previous = path.stat()
    raw.rows.append(second)  # process died after replace, just before LTRIM
    archive_channel(raw, KEY, tmp_path)
    assert raw.rows == []
    assert path.stat().st_mtime_ns == previous.st_mtime_ns
    assert path.stat().st_ino == previous.st_ino


def test_old_misdated_record_is_preserved_outside_the_new_day(tmp_path):
    path = archive_path(tmp_path, 2026, 349)
    path.parent.mkdir(parents=True)
    trace = Trace(np.arange(7, dtype=np.int32), {
        "network": "AU", "station": "TEST", "channel": "BHZ", "sampling_rate": 4,
        "starttime": UTCDateTime("2026-12-13T01:00:00"),
    })
    trace.write(str(path), format="MSEED")
    old = path.read_bytes()
    raw = Buffer(packet("2026-12-15", [7, 8]))
    archive_channel(raw, KEY, tmp_path)
    assert path.with_suffix(".mseed.before-utc-fix").read_bytes() == old
    assert len(samples(path)) == 1
    assert samples(path)[0].data.tolist() == [7, 8]


def test_evicted_and_recreated_key_retains_new_packets(tmp_path, monkeypatch):
    raw = Buffer(packet("2026-12-14", [1, 2]))
    fresh = packet("2026-12-15", [3, 4])
    monkeypatch.setattr(raw, "watch", lambda key: setattr(raw, "rows", [fresh]))
    assert archive_channel(raw, KEY, tmp_path) == 0
    assert raw.rows == [fresh]
    assert samples(archive_path(tmp_path, 2026, 348))[0].data.tolist() == [1, 2]
    assert not archive_path(tmp_path, 2026, 349).exists()


def test_no_interpolation_and_out_of_order_batch(tmp_path):
    raw = Buffer(packet("2026-12-15T00:00:03", [9, 10]), packet("2026-12-15", [1, 2]))
    archive_channel(raw, KEY, tmp_path)
    result = samples(archive_path(tmp_path, 2026, 349))
    assert [t.data.tolist() for t in result] == [[1, 2], [9, 10]]


def test_failed_write_keeps_prior_day_file_and_raw_input(tmp_path, monkeypatch):
    raw = Buffer(packet("2026-12-15", [0, 1]))
    archive_channel(raw, KEY, tmp_path)
    path = archive_path(tmp_path, 2026, 349)
    previous = path.read_bytes()
    msg = packet("2026-12-15T00:00:01", [2, 3])
    raw.rows.append(msg)

    def fail(*args, **kwargs):
        raise OSError("disk full")

    monkeypatch.setattr("obspy.Stream.write", fail)
    with pytest.raises(OSError, match="disk full"):
        archive_channel(raw, KEY, tmp_path)
    assert raw.rows == [msg]
    assert path.read_bytes() == previous


def test_replica_assignment_is_stable_when_other_keys_disappear():
    for key in [KEY, "ori_AU.DPH..BHN", "ori_GE.ABC.00.BHZ"]:
        assert sum(owns_key(key, i, 3) for i in (1, 2, 3)) == 1
        assert owns_key(key, None, 1)
