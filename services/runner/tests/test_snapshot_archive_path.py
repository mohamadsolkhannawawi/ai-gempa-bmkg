"""The snapshot source reads the files exactly where the archiver writes them (FT-WB-03)."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "services" / "runner"), str(ROOT / "ai" / "shared")]
os.environ.setdefault("database_name", "test")

import numpy as np  # noqa: E402
from obspy import Stream, Trace, UTCDateTime  # noqa: E402
from obspy.clients.filesystem.sds import Client  # noqa: E402

from runner import ARCHIVER_FMTSTR  # noqa: E402


def archiver_path(root, tr):
    """Same expression as services/archiver/archiving_app_replica.py."""
    s = tr.stats
    day = s.starttime.datetime.timetuple().tm_yday
    directory = f"{root}/{s.starttime.year}/{s.network}/{s.station}/{s.channel}.D"
    os.makedirs(directory, exist_ok=True)
    return f"{directory}/{s.network}.{s.station}.{s.location}.{s.channel}.D.{s.starttime.year}.{day}.mseed"


def test_snapshot_finds_archiver_files(tmp_path):
    start = UTCDateTime(2026, 1, 5, 10, 0, 0)  # day 5: the archiver writes "5", not "005"
    tr = Trace(np.arange(6000, dtype=np.int32), header={"network": "GE", "station": "TEST", "location": "",
                                                        "channel": "BHZ", "sampling_rate": 20, "starttime": start})
    Stream([tr]).write(archiver_path(tmp_path, tr), format="MSEED")

    default = Client(str(tmp_path))
    assert len(default.get_waveforms("GE", "TEST", "*", "?H?", start, start + 60)) == 0

    archive = Client(str(tmp_path))
    archive.FMTSTR = ARCHIVER_FMTSTR
    st = archive.get_waveforms("GE", "TEST", "*", "?H?", start, start + 60)
    assert len(st) == 1 and st[0].stats.npts > 0
