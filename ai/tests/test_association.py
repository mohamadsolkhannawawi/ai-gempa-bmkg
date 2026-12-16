import itertools
import json

import pytest
from bson import ObjectId
from obspy import UTCDateTime

from conftest import ctx, load_worker

assoc = load_worker("association/association_consumer.py", "association_consumer")

# three stations ~100 km apart around (-7, 110); P01, P02, P04 sit 150-500 km around SOURCE
STATIONS = {"AAA": (-7.0, 110.0), "BBB": (-7.9, 110.0), "CCC": (-7.0, 110.9), "FAR": (-1.0, 120.0),
            "P01": (1.2, 120.6), "P02": (-1.1, 116.9), "P04": (-3.5, 119.0)}
SOURCE = (-0.2, 119.9)
STATION_IDS = {code: str(ObjectId()) for code in STATIONS}


@pytest.fixture(autouse=True)
def stations():
    assoc.db.station.delete_many({})
    assoc.redis_client.flushall()
    for code, (lat, lon) in STATIONS.items():
        assoc.db.station.insert_one({"_id": ObjectId(STATION_IDS[code]), "network": "IA", "code": code,
                                     "latitude": lat, "longitude": lon})


def pick_message(the_ctx, code, second):
    return {"station_id": STATION_IDS[code], "network": "IA", "station": code, "pipeline_ctx": the_ctx,
            "picks": [{"_id": str(ObjectId()), "timestamp": str(UTCDateTime("2026-12-04T01:00:00Z") + second), "window": {"Z": [0.0] * 160}}]}


def sent_clusters():
    return [json.loads(v)[0] for t, v in assoc.producer.sent if t == "cluster"]


def test_low_makes_one_cluster_per_pick():
    before = len(sent_clusters())
    assoc.consume_pick(pick_message(ctx(p_pick="medium", association="low"), "AAA", 10))
    clusters = sent_clusters()[before:]
    assert len(clusters) == 1 and clusters[0]["n_stations"] == 1
    assert clusters[0]["picks"][0]["window"]  # LocMag needs the window


def test_sandbox_associates_exact_station_even_with_duplicate_codes():
    run = ctx(lane="workbench", source="sandbox", run_id="workbench", p_pick="medium", association="medium")
    station = {"network": "GE", "code": "AAA", "longitude": 140.0, "latitude": -3.0}
    other = assoc.db.station.insert_one({**station, "owner_org_id": ObjectId()}).inserted_id
    assoc.db.station.insert_one({**station, "owner_org_id": None})
    own = assoc.db.station.insert_one({**station, "owner_org_id": ObjectId(run["org_ids"][0]),
                                      "longitude": 110.0, "latitude": -7.0}).inserted_id
    message = {**pick_message(run, "AAA", 10), "network": "GE", "station_id": str(own)}
    for bad in (other, ObjectId(), "bad-id", STATION_IDS["AAA"]):
        assert assoc.consume_pick({**message, "station_id": str(bad)}) == []
    assert not assoc.redis_client.keys("*assoc:picks")
    assoc.consume_pick(message)
    assoc.consume_pick(pick_message(run, "BBB", 11))
    assert len(assoc.consume_pick(pick_message(run, "CCC", 12))) == 1
    assert str(own) in {p["station_id"] for p in sent_clusters()[-1]["picks"]}


def test_legacy_pick_uses_visible_station_id_and_low_rejects_private_station():
    run = ctx(lane="old", source="sandbox", run_id="old", p_pick="low", association="low")
    msg = pick_message(run, "AAA", 10)
    msg.pop("station_id")
    assert len(assoc.consume_pick(msg)) == 1
    assert sent_clusters()[-1]["picks"][0]["station_id"] == STATION_IDS["AAA"]
    assoc.db.station.update_one({"code": "AAA"}, {"$set": {"owner_org_id": ObjectId()}})
    assert assoc.consume_pick(msg) == []
    assert assoc.consume_pick({**msg, "station_id": STATION_IDS["AAA"]}) == []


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


@pytest.mark.parametrize("association", ["medium", "high"])
def test_station_running_ahead_does_not_drop_the_event(association):
    # AAA's partition is ahead: its P pick and a pick 3 minutes later (coda) arrive before the
    # lagging stations deliver their P picks; the first AAA pick must still be pending then
    the_ctx = ctx(p_pick="medium", association=association, lane=f"lane-ahead-{association}")
    before = len(sent_clusters())
    assoc.consume_pick(pick_message(the_ctx, "AAA", 10.0))
    assoc.consume_pick(pick_message(the_ctx, "AAA", 190.0))
    assoc.consume_pick(pick_message(the_ctx, "BBB", 10.5))
    assoc.consume_pick(pick_message(the_ctx, "CCC", 10.8))
    clusters = sent_clusters()[before:]
    assert len(clusters) == 1
    assert sorted(p["timestamp"][17:21] for p in clusters[0]["picks"]) == ["10.0", "10.5", "10.8"]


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


@pytest.mark.parametrize("association", ["medium", "high", "extra_high"])
def test_channel_picks_of_one_event_make_one_cluster(association):
    # Z/N/E picks per station; the 2.5 s one survives the channel merge and must be absorbed
    the_ctx = ctx(p_pick="medium", association=association, lane=f"lane-channels-{association}")
    before = len(sent_clusters())
    for code, second in (("AAA", 10.0), ("BBB", 10.5), ("CCC", 10.8)):
        for offset in (0.0, 0.8, 2.5):
            assoc.consume_pick(pick_message(the_ctx, code, second + offset))
    clusters = sent_clusters()[before:]
    assert len(clusters) == 1 and clusters[0]["n_stations"] == 3
    assert assoc.redis_client.ttl(f"lane-channels-{association}:assoc:emitted") > 0


@pytest.mark.parametrize("association", ["high", "extra_high"])
@pytest.mark.parametrize("order", list(itertools.permutations(("P01", "P02", "P04"))))
def test_high_finds_the_source_of_a_regional_event(association, order):
    # P arrivals from SOURCE at Vp 7.8 km/s (profile uses 7.7), delivered in every order
    the_ctx = ctx(p_pick="medium", association=association, lane=f"lane-regional-{association}-{''.join(order)}")
    before = len(sent_clusters())
    arrivals = {code: 5.0 + float(assoc.distance_km(SOURCE, STATIONS[code])) / 7.8 for code in order}
    assert all(150 <= (t - 5.0) * 7.8 <= 500 for t in arrivals.values())
    for code in order:
        assoc.consume_pick(pick_message(the_ctx, code, arrivals[code]))
    clusters = sent_clusters()[before:]
    assert len(clusters) == 1
    assert {p["station"] for p in clusters[0]["picks"]} == set(order)
    assert abs(UTCDateTime(clusters[0]["origin_time"][0]) - (UTCDateTime("2026-12-04T01:00:00Z") + 5.0)) < 2.0
    assert clusters[0]["azimuth_gap"] < 180  # seen from the found source, the stations surround it


def test_association_disabled_does_nothing():
    assert assoc.consume_pick(pick_message(ctx(p_pick="medium"), "AAA", 10)) == []


PALU = {"BKB": (-1.1073, 116.9048), "LUWI": (-1.0418, 122.7717), "TOLI2": (1.11119, 120.78174)}
PALU_IDS = {code: str(ObjectId()) for code in PALU}
PALU_ORIGIN = UTCDateTime("2018-09-28T10:02:45.25Z")
PALU_TRAVEL = {"TOLI2": 27.90, "LUWI": 46.78, "BKB": 47.23}  # iasp91 P times of the Palu 2018 sample


@pytest.mark.parametrize("association", ["high", "extra_high"])
@pytest.mark.parametrize("delay", [0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0])
def test_high_clusters_real_epoch_picks_whatever_their_delay(association, delay):
    # The origin estimates sit ~1.5e9 s from zero. DBSCAN on those raw values lost the 0.2 s spread
    # to rounding in sklearn's distance (x^2 + y^2 - 2xy), so Presisi missed the Palu sample whenever
    # the picker's delay happened to hit it. A picker delay shifts every origin alike and must not matter.
    for code, (lat, lon) in PALU.items():
        assoc.db.station.insert_one({"_id": ObjectId(PALU_IDS[code]), "network": "GE", "code": code,
                                     "latitude": lat, "longitude": lon})
    the_ctx = ctx(p_pick="high", association=association, lane=f"lane-palu-{association}-{delay}")
    before = len(sent_clusters())
    for code in ("TOLI2", "LUWI", "BKB"):
        assoc.consume_pick({"station_id": PALU_IDS[code], "network": "GE", "station": code, "pipeline_ctx": the_ctx,
                            "picks": [{"_id": str(ObjectId()), "timestamp": str(PALU_ORIGIN + PALU_TRAVEL[code] + delay),
                                       "window": {"Z": [0.0] * 160}}]})
    clusters = sent_clusters()[before:]
    assert len(clusters) == 1 and clusters[0]["n_stations"] == 3
    assert abs(UTCDateTime(clusters[0]["origin_time"][0]) - (PALU_ORIGIN + delay)) < 5.0


SANI = (-2.0496, 125.9881)
# Presisi picks of e2e run 20261212-082847 (samples/palu-2018-mseed.zip): the CNN kept TOLI2, LUWI
# and SANI; SANI lies ~590 km from the grid-searched source, beyond the old 500 km high limit
PRESISI_PICKS = [("TOLI2", "10:03:12.119"), ("TOLI2", "10:03:15.069"), ("LUWI", "10:03:33.469"),
                 ("LUWI", "10:03:34.769"), ("SANI", "10:04:17.269"), ("SANI", "10:04:17.619")]


@pytest.mark.parametrize("association", ["high", "extra_high"])
@pytest.mark.parametrize("order", list(itertools.permutations(("TOLI2", "LUWI", "SANI"))))
def test_high_associates_the_palu_sample_picks(association, order):
    # stations sit on different partitions, so their picks reach association in any order
    stations = {"TOLI2": PALU["TOLI2"], "LUWI": PALU["LUWI"], "SANI": SANI}
    ids = {code: str(ObjectId()) for code in stations}
    for code, (lat, lon) in stations.items():
        assoc.db.station.insert_one({"_id": ObjectId(ids[code]), "network": "GE", "code": code,
                                     "latitude": lat, "longitude": lon})
    the_ctx = ctx(p_pick="high", association=association, lane=f"lane-palu-picks-{association}-{''.join(order)}")
    before = len(sent_clusters())
    for code, clock in sorted(PRESISI_PICKS, key=lambda p: order.index(p[0])):
        assoc.consume_pick({"station_id": ids[code], "network": "GE", "station": code, "pipeline_ctx": the_ctx,
                            "picks": [{"_id": str(ObjectId()), "timestamp": f"2018-09-28T{clock}Z", "window": {"Z": [0.0] * 160}}]})
    clusters = sent_clusters()[before:]
    assert len(clusters) == 1 and clusters[0]["n_stations"] == 3
    assert abs(UTCDateTime(clusters[0]["origin_time"][0]) - PALU_ORIGIN) < 30


def test_env_is_scoped_and_validated(monkeypatch):
    run = ctx(p_pick="medium", association="medium")
    monkeypatch.setenv("ASSOC_MEDIUM_MAX_DISTANCE_KM", "50")
    for i, code in enumerate(["AAA", "BBB", "CCC"]):
        assert not assoc.consume_pick(pick_message(run, code, i))
    assert assoc.association_params(ctx(p_pick="medium", association="high"))["max_distance_km"] == 600
    monkeypatch.setenv("ASSOC_MEDIUM_MAX_DISTANCE_KM", "nan")
    with pytest.raises(ValueError):
        assoc.association_params(run)


def test_simultaneous_distant_groups_are_independent():
    run = ctx(p_pick="medium", association="medium")
    for i, code in enumerate(["AAA", "BBB", "CCC"]):
        result = assoc.consume_pick(pick_message(run, code, i))
    assert len(result) == 1
    for i, code in enumerate(["P01", "P02", "P04"]):
        assoc.db.station.update_one({"code": code}, {"$set": {"latitude": -22 + i / 10, "longitude": -69}})
        result = assoc.consume_pick(pick_message(run, code, i))
    assert len(result) == 1


@pytest.mark.parametrize("tier", ["high", "extra_high"])
def test_interleaved_dateline_and_chile(tier):
    run = ctx(p_pick="medium", association=tier)
    emitted = []
    for i, code in enumerate(["AAA", "P01", "BBB", "P02", "CCC", "P04"]):
        lat, lon = [(-17, 179.9), (-22, -69), (-17, -179.9), (-22, -69.2),
                    (-17.1, 180), (-22.1, -69.1)][i]
        assoc.db.station.update_one({"code": code}, {"$set": {"latitude": lat, "longitude": lon}})
        emitted.extend(assoc.consume_pick(pick_message(run, code, 10)))
    assert len(emitted) == 2


def test_opposite_sides_of_one_source_are_absorbed():
    run = ctx(p_pick="medium", association="medium")
    emitted = []
    for i, code in enumerate(["AAA", "BBB", "CCC", "P01", "P02", "P04"]):
        point = {"latitude": i / 100, "longitude": -4.1 if i < 3 else 4.1}
        assoc.db.station.update_one({"code": code}, {"$set": point})
        emitted.extend(assoc.consume_pick(pick_message(run, code, 10)))
    assert len(emitted) == 1
