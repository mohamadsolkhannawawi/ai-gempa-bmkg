"""Workbench FDSN source: the station's server_fdsn may be a URL, an ObsPy short name or a host."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "services" / "runner"), str(ROOT / "ai" / "shared")]
os.environ.setdefault("database_name", "test")

import runner  # noqa: E402

from obspy.clients.fdsn.header import URL_MAPPINGS  # noqa: E402


def test_short_name_of_the_seeded_catalog_stays_a_short_name():
    assert runner.fdsn_base("GFZ") == "GFZ"
    assert "GFZ" in URL_MAPPINGS


def test_urls_and_hosts():
    assert runner.fdsn_base("https://geofon.gfz.de") == "https://geofon.gfz.de"
    assert runner.fdsn_base("fdsn-api:8002") == "http://fdsn-api:8002"
    assert runner.fdsn_base(" ") is None
    assert runner.fdsn_base(None) is None
