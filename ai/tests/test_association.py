import json

import pytest
from bson import ObjectId

from conftest import ctx, load_worker

assoc = load_worker("association/association_consumer.py", "association_consumer")

# three stations ~100 km apart around (-7, 110)
STATIONS = {"AAA": (-7.0, 110.0), "BBB": (-7.9, 110.0), "CCC": (-7.0, 110.9), "FAR": (-1.0, 120.0)}


@pytest.fixture(autouse=True)
def stations():
    assoc._stations.clear()
    assoc.redis_client.flushall()
    for code, (lat, lon) in STATIONS.items():
        assoc.db.station.update_one({"network": "IA", "code": code}, {"$set": {"latitude": lat, "longitude": lon}}, upsert=True)


def pick_message(the_ctx, code, second):
    return {"station_id": str(ObjectId()), "network": "IA", "station": code, "pipeline_ctx": the_ctx,
            "picks": [{"_id": str(ObjectId()), "timestamp": f"2026-12-04T01:00:{second:06.3f}Z", "window": {"Z": [0.0] * 160}}]}


def sent_clusters():
    return [json.loads(v)[0] for t, v in assoc.producer.sent if t == "cluster"]


def test_low_makes_one_cluster_per_pick():
    before = len(sent_clusters())
    assoc.consume_pick(pick_message(ctx(p_pick="medium", association="low"), "AAA", 10))
    clusters = sent_clusters()[before:]
    assert len(clusters) == 1 and clusters[0]["n_stations"] == 1
    assert clusters[0]["picks"][0]["window"]  # LocMag needs the window


def test_medium_waits_for_three_nearby_stations():
    the_ctx = ctx(p_pick="medium", association="medium")
    before = len(sent_clusters())
    assert assoc.consume_pick(pick_message(the_ctx, "AAA", 10)) == []
    assert assoc.consume_pick(pick_message(the_ctx, "FAR", 11)) == []  # too far away to join
    assert assoc.consume_pick(pick_message(the_ctx, "BBB", 12)) == []
    assert len(assoc.consume_pick(pick_message(the_ctx, "CCC", 13))) == 1
    cluster = sent_clusters()[before:][0]
    assert cluster["n_stations"] == 3 and {p["station"] for p in cluster["picks"]} == {"AAA", "BBB", "CCC"}
    assert "azimuth_gap" not in cluster


def test_pending_picks_outlive_partition_lag():
    # stations on a lagging waveform partition deliver their picks minutes later (wall clock)
    assoc.consume_pick(pick_message(ctx(p_pick="medium", association="medium"), "AAA", 10))
    (key,) = assoc.redis_client.keys("*assoc:picks")
    assert assoc.redis_client.ttl(key) > 4 * 30


def test_high_clusters_consistent_origin_times_and_reports_gap():
    the_ctx = ctx(p_pick="medium", association="high", lane="lane-high")
    before = len(sent_clusters())
    # arrivals consistent with one source near the centroid: within eps of each other
    for code, second in (("AAA", 10.0), ("BBB", 10.5), ("CCC", 10.8)):
        assoc.consume_pick(pick_message(the_ctx, code, second))
    clusters = sent_clusters()[before:]
    assert len(clusters) == 1
    assert 0 < clusters[0]["azimuth_gap"] <= 360 and clusters[0]["rms_residual"] >= 0
    saved = assoc.cluster_col.find_one({"_id": ObjectId(clusters[0]["_id"])})
    assert saved["execution_meta"]["tiers"]["association"] == "high" and saved["source"] == "live"


def test_association_disabled_does_nothing():
    assert assoc.consume_pick(pick_message(ctx(p_pick="medium"), "AAA", 10)) == []
