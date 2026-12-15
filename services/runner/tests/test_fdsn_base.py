"""Workbench FDSN source: the station's server_fdsn may be a URL, an ObsPy short name or a host."""
import os
import sys
from pathlib import Path
from unittest.mock import Mock, call

import numpy as np
import pytest
from obspy import Stream, Trace, UTCDateTime
from obspy.clients import fdsn
from obspy.clients.fdsn.header import FDSNException, FDSNNoDataException, URL_MAPPINGS

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "services" / "runner"), str(ROOT / "ai" / "shared")]
os.environ.setdefault("database_name", "test")

import runner  # noqa: E402


def test_catalog_providers_use_valid_obspy_bases():
    assert runner.fdsn_base(" EARTHSCOPE ") == "https://service.earthscope.org"
    assert runner.fdsn_base("earthscope") == "https://service.earthscope.org"
    assert runner.fdsn_base("AUSPASS") == URL_MAPPINGS["AUSPASS"]
    assert runner.fdsn_base("GFZ") == "GFZ"
    assert "GFZ" in URL_MAPPINGS


def test_urls_and_hosts():
    assert runner.fdsn_base("https://geofon.gfz.de") == "https://geofon.gfz.de"
    assert runner.fdsn_base("fdsn-api:8002") == "http://fdsn-api:8002"
    assert runner.fdsn_base(" ") is None
    assert runner.fdsn_base(None) is None


def fdsn_run():
    return {"source_type": "fdsn", "inputs": {
        "start": "2024-04-09T09:47:00Z", "end": "2024-04-09T09:57:00Z", "server": "station",
        "stations": [{"network": "PS", "code": code, "server_fdsn": "EARTHSCOPE"} for code in ("JAY", "KOR")],
    }}


def test_no_data_at_one_station_preserves_other_waveforms(monkeypatch):
    run = fdsn_run()
    start = UTCDateTime(run["inputs"]["start"])
    trace = Trace(np.arange(100), header={"station": "KOR", "network": "PS", "channel": "BHZ", "starttime": start})
    client = Mock()
    client.return_value.get_waveforms.side_effect = [FDSNNoDataException("empty"), Stream([trace])]
    monkeypatch.setattr(fdsn, "Client", client)
    stream = runner.load_stream(run)
    assert [tr.id for tr in stream] == ["PS.KOR..BHZ"]
    assert client.call_args_list == [call("https://service.earthscope.org", timeout=30)] * 2
    assert client.return_value.get_waveforms.call_args_list == [
        call("PS", code, "*", "?H?", start, start + 600) for code in ("JAY", "KOR")
    ]


def test_all_stations_without_data_fail_the_run(monkeypatch):
    client = Mock()
    client.return_value.get_waveforms.side_effect = FDSNNoDataException("empty")
    monkeypatch.setattr(fdsn, "Client", client)
    with pytest.raises(ValueError, match="FDSN"):
        runner.load_stream(fdsn_run())
    assert client.return_value.get_waveforms.call_count == 2


def test_other_fdsn_failures_are_not_treated_as_no_data(monkeypatch):
    client = Mock()
    client.return_value.get_waveforms.side_effect = FDSNException("service unavailable")
    monkeypatch.setattr(fdsn, "Client", client)
    with pytest.raises(FDSNException, match="service unavailable"):
        runner.load_stream(fdsn_run())
