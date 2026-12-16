"""Regression cases for real inclusive FDSN intervals and multiple instruments."""
import os
import sys
from pathlib import Path

import numpy as np
from obspy import Stream, Trace, UTCDateTime
from obspy.clients import fdsn

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "services" / "runner"), str(ROOT / "ai" / "shared")]
os.environ.setdefault("database_name", "test")

import runner  # noqa: E402


def trace(channel="BHZ", loc="00", n=401, second=0, rate=40):
    return Trace(np.arange(n), header=dict(network="AU", station="KDU", location=loc,
                                           channel=channel, sampling_rate=rate, starttime=UTCDateTime(second)))


def test_inclusive_endpoint_does_not_create_a_single_sample_chunk():
    pieces = [message for _, message in runner.chunks(Stream([trace()]))]
    assert [m["npts"] for m in pieces] == [200, 201]
    assert [x for m in pieces for x in m["waveform"]] == list(range(401))
    assert UTCDateTime(pieces[-1]["endtime"]) == UTCDateTime(10)


def load(monkeypatch, traces):
    class Client:
        def __init__(self, *args, **kwargs):
            pass

        def get_waveforms(self, *args):
            return Stream(traces)

    monkeypatch.setattr(fdsn, "Client", Client)
    return runner.load_stream({"source_type": "fdsn", "inputs": {
        "start": "2024-04-09T09:47:00Z", "end": "2024-04-09T09:57:00Z",
        "server": "station", "stations": [{"network": "AU", "code": "KDU", "server_fdsn": "EARTHSCOPE"}]}})


def test_fdsn_uses_one_complete_instrument_and_preserves_gaps(monkeypatch):
    traces = [trace("BH" + c, "00", 200, second) for c in "ZNE" for second in [0, 6]]
    traces += [trace("SH" + c, "", 200) for c in "ZNE"] + [trace("BHZ", "10", 600)]
    result = load(monkeypatch, traces)
    assert {tr.id for tr in result} == {"AU.KDU.00.BH" + c for c in "ZNE"}
    assert len(result) == 6 and len(result.get_gaps()) == 3


def test_fdsn_tie_prefers_bh_and_keeps_sh_if_only_option(monkeypatch):
    bh = [trace("BH" + c, "", 201, rate=20) for c in "ZNE"]
    sh = [trace("SH" + c, "", 501, rate=50) for c in "ZNE"]
    for group, prefix in [(sh + bh, "BH"), (sh, "SH")]:
        assert {tr.stats.channel for tr in load(monkeypatch, group)} == {prefix + c for c in "ZNE"}
