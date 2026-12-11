"""The runner waits until P-Pick has consumed the run's waveforms, on kafka-python 2.x and 3.x."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "services" / "runner"), str(ROOT / "ai" / "shared")]
os.environ.setdefault("database_name", "test")

import runner  # noqa: E402

OFFSETS = {("waveform", 0): 12}


class AdminV2:
    def list_consumer_group_offsets(self, group):
        assert group == "seisra-p-pick"
        return OFFSETS


class AdminV3:
    def list_group_offsets(self, group_specs):
        return {group_specs: OFFSETS}


def test_group_offsets_on_both_client_versions():
    assert runner.group_offsets(AdminV2(), "seisra-p-pick") == OFFSETS
    assert runner.group_offsets(AdminV3(), "seisra-p-pick") == OFFSETS
