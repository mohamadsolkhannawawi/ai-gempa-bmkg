"""Workbench scenario output (PRD D9): every enabled stage shows output, shaped by its tier."""
import sys
from pathlib import Path

import mongomock
import numpy as np
from obspy import Stream, Trace, UTCDateTime

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "ai" / "shared"), str(ROOT / "services" / "runner")]

import scenario  # noqa: E402

START = UTCDateTime("2026-12-04T01:00:00Z")
STATIONS = [("AAA", -7.0, 110.0, 20), ("BBB", -7.4, 110.5, 26), ("CCC", -6.8, 110.9, 31)]


def setup():
    db = mongomock.MongoClient().db
    stream = Stream()
    for code, lat, lon, onset in STATIONS:
        db.station.insert_one({"network": "IA", "code": code, "latitude": lat, "longitude": lon})
        rng = np.random.default_rng(len(code) + onset)
        for comp in "ZNE":
            data = rng.normal(0, 1, 60 * 20)
            data[onset * 20:] += 30 * np.sin(np.arange(len(data) - onset * 20) / 2)
            stream += Trace(data, header={"network": "IA", "station": code, "channel": f"HH{comp}",
                                          "sampling_rate": 20, "starttime": START})
    return db, stream


def ctx_for(run_id, **tiers):
    return {"lane_id": run_id, "org_ids": ["6b0000000000000000000001"], "run_id": run_id, "source": "sandbox",
            "stages": [s for s in ("p_pick", "phase_arrival", "association", "locmag") if s in tiers], "tiers": tiers,
            "tier_status": {}, "weight": 8, "billing_weight": 8, "degraded": None}


def station_doc_for(db):
    return lambda net, code, org: db.station.find_one({"network": net, "code": code})


def run(db, stream, run_id, **tiers):
    return scenario.fill(db, {"run_id": run_id, "org_id": "org"}, ctx_for(run_id, **tiers), stream, station_doc_for(db))


def test_extra_high_everywhere_gives_full_output_with_tier_fields():
    db, stream = setup()
    added = run(db, stream, "xh", p_pick="extra_high", phase_arrival="extra_high", association="extra_high", locmag="extra_high")
    assert added == {"pick": 3, "arrival": 6, "cluster": 1, "event": 1}
    picks = list(db.pick.find({"run_id": "xh"}))
    assert all({"confidence", "pick_quality", "uncertainty_sec"} <= set(p) for p in picks)
    assert sorted(p["timestamp"] for p in picks)[0] < START.datetime.replace(second=25)  # earliest onset found
    s = db.arrival.find_one({"run_id": "xh", "phase_type": "S"})
    assert "dt_s" in s and s["sp_interval"] >= 1.0
    cluster = db.cluster.find_one({"run_id": "xh"})
    assert cluster["n_stations"] == 3 and "association_probability" in cluster and "azimuth_gap" in cluster
    event = db.event.find_one({"run_id": "xh"})
    assert "error_ellipse" in event and event["arrival_source"] == "phase_arrival" and len(event["station_magnitude"]) == 3
    assert event["execution_meta"]["scenario"] is True and "error_ellipse" in event["execution_meta"]["simulated"]["locmag"]
    assert db.magnitude.find_one({"_id": event["magnitude_ids"][0]})["value"] >= 4.2


def test_low_everywhere_gives_minimal_output():
    db, stream = setup()
    added = run(db, stream, "low", p_pick="low", phase_arrival="low", association="low", locmag="low")
    assert added == {"pick": 3, "arrival": 3, "cluster": 3, "event": 1}
    assert not any("confidence" in p for p in db.pick.find({"run_id": "low"}))
    assert db.arrival.count_documents({"run_id": "low", "phase_type": "S"}) == 0
    event = db.event.find_one({"run_id": "low"})
    assert event["depth_fixed"] is True and event["depth"] == 10 and "erh_km" not in event


def test_real_output_is_kept_and_disabled_stages_stay_empty():
    db, stream = setup()
    db.pick.insert_one({"station_id": db.station.find_one({"code": "AAA"})["_id"], "timestamp": (START + 20).datetime,
                        "run_id": "real", "source": "sandbox"})
    added = run(db, stream, "real", p_pick="medium", association="medium")
    assert "pick" not in added and db.pick.count_documents({"run_id": "real"}) == 1  # the real pick stays alone
    assert added == {"cluster": 1}
    assert db.event.count_documents({"run_id": "real"}) == 0 and db.arrival.count_documents({"run_id": "real"}) == 0
