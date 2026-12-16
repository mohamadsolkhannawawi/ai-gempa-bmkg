"""F11.3: the association evidence script must measure a cluster the way the worker's rule does."""
import importlib.util
from datetime import datetime, timedelta
from pathlib import Path

path = Path(__file__).resolve().parents[3] / "tests" / "server" / "association_evidence.py"
spec = importlib.util.spec_from_file_location("association_evidence", path)
evidence = importlib.util.module_from_spec(spec)
spec.loader.exec_module(evidence)

RULE = {"algorithm": "time_window", "window_sec": 30, "max_distance_km": 500, "min_stations": 3}
T0 = datetime(2026, 12, 15, 15, 48, 33, 760000)


def pick(station, delay, lon, lat=0.0):
    return {"station": station, "time": T0 + timedelta(seconds=delay), "lat": lat, "lon": lon}


def test_three_stations_inside_window_and_distance_meet_the_rule():
    # one degree of longitude at the equator is 111.19 km
    result = evidence.measure([pick("AU.KIM05", 18.57, 121), pick("AU.KIM08", 0, 120), pick("S1.AUBRM", 15.87, 122)], RULE)
    assert result["stations"] == 3 and result["span_s"] == 18.57 and result["meets_rule"] is True
    assert [r["station"] for r in result["rows"]] == ["AU.KIM08", "S1.AUBRM", "AU.KIM05"]
    assert result["rows"][1]["distance_km"] == 222.39 and result["max_distance_km"] == 222.39


def test_channels_of_one_station_count_once():
    picks = [pick("AU.KIM08", 0, 120), pick("AU.KIM08", 0.4, 120), pick("AU.KIM05", 5, 121)]
    result = evidence.measure(picks, RULE)
    assert result["stations"] == 2 and result["meets_rule"] is False


def test_outside_the_window_or_the_distance_fails():
    late = evidence.measure([pick("A.A", 0, 120), pick("B.B", 10, 121), pick("C.C", 30.5, 122)], RULE)
    far = evidence.measure([pick("A.A", 0, 120), pick("B.B", 10, 121), pick("C.C", 20, 124.6)], RULE)
    assert late["meets_rule"] is False and far["meets_rule"] is False and far["max_distance_km"] > 500


def test_missing_pick_or_coordinates_gives_no_verdict():
    gone = evidence.measure([pick("A.A", 0, 120), pick("B.B", 10, 121), {"station": None, "time": None, "lat": None, "lon": None}], RULE)
    nowhere = evidence.measure([pick("A.A", 0, 120), pick("B.B", 10, 121), pick("C.C", 20, None, None)], RULE)
    assert gone["complete"] is False and "meets_rule" not in gone
    assert nowhere["complete"] is False and "meets_rule" not in nowhere and "distance_km" not in nowhere["rows"][2]
    assert evidence.measure([], RULE) == {"stations": 0, "complete": False, "rows": []}


def test_travel_time_tiers_are_measured_without_a_verdict():
    rule = {"algorithm": "dbscan_traveltime", "window_sec": 60, "max_distance_km": 600, "min_stations": 3}
    result = evidence.measure([pick("A.A", 0, 120), pick("B.B", 10, 121), pick("C.C", 20, 122)], rule)
    assert result["complete"] is True and "meets_rule" not in result and result["span_s"] == 20.0
