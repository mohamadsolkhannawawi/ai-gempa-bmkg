"""A stage that produced nothing says why (PRD D10), instead of showing made-up output."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "services" / "runner"), str(ROOT / "ai" / "shared")]
os.environ.setdefault("database_name", "test")

import runner  # noqa: E402  (MongoClient connects lazily)

ALL = {s: {"enabled": True, "tier": "high"} for s in ("p_pick", "phase_arrival", "association", "locmag")}
ZERO = {"pick": 0, "arrival": 0, "cluster": 0, "event": 0}


def test_no_pick_explains_every_stage():
    assert runner.empty_reasons(ALL, ZERO, 5) == {s: "no_pick" for s in ALL}


def test_too_few_stations_for_a_multi_station_association():
    counts = {**ZERO, "pick": 2, "arrival": 3}
    assert runner.empty_reasons(ALL, counts, 2) == {"association": "min_stations", "locmag": "min_stations"}


def test_disabled_stages_and_full_results_need_no_reason():
    spec = {**ALL, "phase_arrival": {"enabled": False}}
    assert runner.empty_reasons(spec, {"pick": 4, "arrival": 0, "cluster": 1, "event": 1}, 4) == {}
