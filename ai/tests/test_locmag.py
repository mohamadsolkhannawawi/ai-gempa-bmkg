import numpy as np
import pytest
from bson import ObjectId

from conftest import ctx, load_worker

locmag = load_worker("locmag/locmag_consumer.py", "locmag_consumer")


@pytest.fixture(autouse=True)
def fake_model(monkeypatch):
    """The CNN predicts offsets that differ a little per station (by the window's first sample)."""
    def predict(arrays, tier=None):
        return np.array([[10.0 + a[5, 0] * 1000, 5.0, 12.0 + a[5, 0] * 100, 4.5 + a[5, 0] * 10, 8.0] for a in arrays])
    monkeypatch.setattr(locmag, "predict", predict)
    locmag.db.station.delete_many({})
    for i, code in enumerate(("AAA", "BBB", "CCC")):
        locmag.db.station.update_one({"network": "IA", "code": code},
                                     {"$set": {"latitude": -7.0 - i, "longitude": 110.0 + i}}, upsert=True)


def cluster(the_ctx, n=3):
    picks = []
    for i, code in enumerate(("AAA", "BBB", "CCC")[:n]):
        window = {c: [float(j % 7) * (i + 1) for j in range(160)] for c in "ZNE"}
        picks.append({"_id": str(ObjectId()), "network": "IA", "station": code,
                      "timestamp": f"2026-12-04T01:00:{10 + i:02d}.000000Z", "window": window})
    return {"_id": str(ObjectId()), "origin_time": ["2026-12-04T01:00:00Z"], "picks": picks, "pipeline_ctx": the_ctx}


def test_low_fixes_depth_and_skips_uncertainty():
    event = locmag.process_cluster_data(cluster(ctx(p_pick="low", association="low", locmag="low"), n=1))
    assert event["depth"] == 10 and event["depth_fixed"] is True
    assert "erh_km" not in event and "error_ellipse" not in event
    assert event["arrival_source"] == "p_pick"  # Phase Arrival is off
    saved = locmag.event_col.find_one({"_id": ObjectId(event["_id"])})
    assert saved["source"] == "live" and saved["execution_meta"]["tiers"]["locmag"] == "low"
    assert saved["execution_meta"]["stages_skipped"] == ["phase_arrival"]


def test_medium_reports_station_magnitude_only():
    event = locmag.process_cluster_data(cluster(ctx(p_pick="medium", association="medium", locmag="medium")))
    assert "station_magnitude" in event and "erh_km" not in event and "depth_fixed" not in event


def test_sandbox_locates_from_exact_owned_station_and_refreshes_coordinates():
    run = ctx(lane="run", source="sandbox", run_id="run", p_pick="medium", association="medium", locmag="medium")
    data = cluster(run, n=1)
    pick = data["picks"][0]
    pick["network"] = "GE"
    station = {"network": "GE", "code": "AAA", "latitude": -2.0, "longitude": 140.0}
    private = locmag.db.station.insert_one({**station, "owner_org_id": ObjectId()}).inserted_id
    own = locmag.db.station.insert_one({**station, "owner_org_id": ObjectId(run["org_ids"][0]),
                                       "latitude": -7.0, "longitude": 110.0}).inserted_id
    shared = locmag.db.station.insert_one({**station, "owner_org_id": None}).inserted_id
    for bad in (private, ObjectId(), "bad-id", locmag.db.station.find_one({"network": "IA"})["_id"]):
        pick["station_id"] = str(bad)
        assert locmag.process_cluster_data(data) is None
    pick["station_id"] = str(own)
    event = locmag.process_cluster_data(data)
    assert event["longitude"] == pytest.approx(110 + 15 / locmag.DEGRE_CONVERSION)
    locmag.db.station.update_one({"_id": own}, {"$set": {"longitude": 115.0}})
    assert locmag.process_cluster_data(data)["longitude"] == pytest.approx(115 + 15 / locmag.DEGRE_CONVERSION)
    pick["station_id"] = str(shared)
    assert locmag.process_cluster_data(data)["longitude"] == pytest.approx(140 + 15 / locmag.DEGRE_CONVERSION)


def test_legacy_cluster_cannot_use_another_organizations_station():
    data = cluster(ctx(lane="old", source="sandbox", run_id="old", locmag="medium"), n=1)
    locmag.db.station.update_one({"code": "AAA"}, {"$set": {"owner_org_id": ObjectId()}})
    assert locmag.process_cluster_data(data) is None


def test_high_uses_every_station_and_reports_spread():
    event = locmag.process_cluster_data(cluster(ctx(p_pick="medium", association="medium", locmag="high")))
    assert len(event["station_magnitude"]) == 3
    assert event["erh_km"] > 0 and "mag_uncertainty" in event and "error_ellipse" not in event


def test_extra_high_bootstrap_gives_error_ellipse():
    event = locmag.process_cluster_data(cluster(ctx(p_pick="medium", association="high", locmag="extra_high")))
    ellipse = event["error_ellipse"]
    assert ellipse["major_km"] >= ellipse["minor_km"] >= 0
    assert event["confidence_level"] == 0.9 and len(event["station_residuals"]) == 3


def test_locmag_disabled_does_nothing():
    assert locmag.process_cluster_data(cluster(ctx(p_pick="medium", association="medium"))) is None


def test_waits_for_phase_arrival_when_enabled(monkeypatch):
    the_cluster = cluster(ctx(p_pick="medium", phase_arrival="medium", association="medium", locmag="medium"), n=1)
    pick_id = the_cluster["picks"][0]["_id"]
    import json
    locmag.redis_client.set(f"arrival_pick:{pick_id}", json.dumps(
        {"picks": [{"_id": str(ObjectId()), "type": "P", "timestamp": "t"}, {"_id": str(ObjectId()), "type": "S", "timestamp": "t2"}]}))
    event = locmag.process_cluster_data(the_cluster)
    assert event["arrival_source"] == "phase_arrival"
    assert [a["type"] for a in event["arrivals"]] == ["P", "S"]
