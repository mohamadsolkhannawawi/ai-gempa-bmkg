"""F3.2, F3.9-F3.10 and F4: lanes, jobs, Workbench runs."""
import io
import zipfile
from datetime import timedelta

import numpy as np
import pytest
from obspy import Stream, Trace, UTCDateTime

from conftest import db, make_org, member
from services import billing_service
from services.lane_service import sync_lanes
from services.pricing_service import MILLI, preset_spec


def station(code):
    return db.station.insert_one({"code": code, "name": code, "network": "IA", "latitude": -7, "longitude": 110,
                                  "channel": ["BHZ", "BHN", "BHE"]}).inserted_id


def enable(org, sid):
    db.org_stations.insert_one({"org_id": org["_id"], "station_id": sid, "enabled": True, "added_at": billing_service.now()})


def test_orgs_with_the_same_pipeline_share_a_lane():
    a, b = make_org("A"), make_org("B")
    enable(a, station("AAA"))
    enable(b, station("BBB"))
    sync_lanes(db)
    lanes = list(db.pipeline_lanes.find())
    assert len(lanes) == 1 and set(lanes[0]["org_ids"]) == {a["_id"], b["_id"]}
    assert lanes[0]["lane_id"].startswith("std-") and len(lanes[0]["stations"]) == 2


def test_custom_pipeline_gets_its_own_lane(client):
    org = make_org()
    enable(org, station("AAA"))
    admin = member(client, org, "adm", "org_admin")
    custom = {s: ({"enabled": True, "tier": "medium"} if s in ("p_pick", "association") else {"enabled": False})
              for s in ("p_pick", "phase_arrival", "association", "locmag")}
    client.post("/api/v1/pipeline/apply", json={"mode": "custom", "stages": custom}, headers=admin)
    lane = db.pipeline_lanes.find_one({"org_ids": org["_id"]})
    assert lane["lane_id"].startswith("cus-") and lane["spec"]["locmag"] == {"enabled": False}


def test_credit_guard_switches_to_fallback_and_back():
    from jobs.run import credit_guard

    org = make_org()
    for i in range(7):
        enable(org, station(f"S{i}"))
    sync_lanes(db)
    billing_service.charge(db, org["_id"], 31_000 * MILLI, "live")
    credit_guard(db)
    lane = db.pipeline_lanes.find_one({"org_ids": org["_id"]})
    assert lane["degraded"] == {"reason": "quota_exhausted"} and lane["billing_weight"] == 0
    assert len(lane["stations"]) == 5 and all(e.get("tier") == "low" for e in lane["spec"].values() if e.get("enabled"))
    assert db.notifications.count_documents({"org_id": org["_id"], "type": "credits_100"}) == 1
    billing_service._apply_topup(db, org["_id"], 10_000, "test")
    credit_guard(db)
    assert db.pipeline_lanes.find_one({"org_ids": org["_id"]})["degraded"] is None


def test_usage_meter_charges_measured_minutes_once(monkeypatch):
    from jobs import run as jobs

    org = make_org()
    ids = [station(f"S{i}") for i in range(2)]
    for sid in ids:
        enable(org, sid)
    monkeypatch.setattr(jobs, "station_sent_data", lambda r, s, since: True)
    hour = billing_service.now().replace(minute=0, second=0, microsecond=0) - timedelta(hours=3)
    for minute in range(60):
        if minute == 30:  # one station is switched off halfway
            db.org_stations.update_one({"station_id": ids[1]}, {"$set": {"enabled": False}})
        jobs.usage_sample(db, None, hour + timedelta(minutes=minute))
        jobs.usage_sample(db, None, hour + timedelta(minutes=minute))  # a repeated tick
    expected = 12 * MILLI  # 1.5 station-hours x Standard weight 8
    bal = billing_service.balance(db, org["_id"])
    assert bal["accrued"] == bal["used"] == expected and bal["left"] == 30_000 * MILLI - expected
    for _ in range(2):  # a late run after downtime, then a restart
        jobs.usage_meter(db, hour + timedelta(hours=3))
    bal = billing_service.balance(db, org["_id"])
    assert bal["accrued"] == 0 and bal["used"] == expected
    assert db.credit_ledger.count_documents({"type": "usage"}) == 1


def test_silent_stations_and_the_running_hour_are_not_charged(monkeypatch):
    from jobs import run as jobs

    org = make_org()
    enable(org, station("S1"))
    hour = billing_service.now().replace(minute=0, second=0, microsecond=0)
    monkeypatch.setattr(jobs, "station_sent_data", lambda r, s, since: False)
    jobs.usage_sample(db, None, hour)
    assert db.usage_minutes.count_documents({}) == 0
    monkeypatch.setattr(jobs, "station_sent_data", lambda r, s, since: True)
    jobs.usage_sample(db, None, hour)
    jobs.usage_meter(db, hour)
    assert db.credit_ledger.count_documents({"type": "usage"}) == 0


def test_running_hour_already_triggers_the_fallback(monkeypatch):
    from jobs import run as jobs

    org = make_org()
    enable(org, station("S1"))
    billing_service.charge(db, org["_id"], 30_000 * MILLI - 100, "live")
    monkeypatch.setattr(jobs, "station_sent_data", lambda r, s, since: True)
    at = billing_service.now()
    jobs.usage_sample(db, None, at)
    jobs.credit_guard(db)
    assert db.organizations.find_one({"_id": org["_id"]})["credits_exhausted"] is True
    jobs.usage_sample(db, None, at + timedelta(minutes=1))  # the fallback lane is free
    assert sum(len(r["minutes"]) for r in db.usage_minutes.find()) == 1


def test_compliance_audit_flags_mismatching_results():
    from jobs.run import compliance_audit

    org = make_org()
    since = billing_service.now() - timedelta(minutes=5)
    db.event.insert_one({"source": "live", "org_ids": [org["_id"]], "created_at": billing_service.now(),
                         "execution_meta": {"tiers": {"p_pick": "high"}}})
    assert compliance_audit(db, since) == 1
    assert db.alerts.count_documents({"type": "compliance_mismatch"}) == 1


def miniseed_zip(seconds=120, stations=("AAA",)):
    stream = Stream()
    start = UTCDateTime("2026-12-04T01:00:00")
    for code in stations:
        for comp in "ZNE":
            stream += Trace(np.random.default_rng(0).normal(0, 1, seconds * 20).astype("float32"),
                            header={"network": "IA", "station": code, "channel": f"BH{comp}", "sampling_rate": 20, "starttime": start})
    data = io.BytesIO()
    stream.write(data, format="MSEED")
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        archive.writestr("event.mseed", data.getvalue())
    return out.getvalue()


@pytest.fixture
def uploads(tmp_path, monkeypatch):
    import services.run_service as run_service

    monkeypatch.setattr(run_service, "UPLOAD_ROOT", str(tmp_path))
    return tmp_path


def test_upload_estimate_and_run_reserve_credits(client, uploads):
    org = make_org()
    station("AAA")
    operator = member(client, org, "opi", "operator")
    res = client.post("/api/v1/runs/upload", files={"file": ("event.zip", miniseed_zip(), "application/zip")}, headers=operator)
    data = res.json()["data"]
    assert data["summary"]["stations"][0]["components"] == ["E", "N", "Z"] and data["unknown_stations"] == []
    body = {"source_type": "upload", "inputs": {"upload_id": data["upload_id"]}, "spec": preset_spec("standard")}
    estimate = client.post("/api/v1/runs/estimate", json=body, headers=operator).json()["data"]
    hours = data["summary"]["station_hours"]
    assert estimate["runs"][0]["credits"] == pytest.approx(8 * hours, abs=0.002)
    runs = client.post("/api/v1/runs", json={**body, "specs": [preset_spec("standard"), preset_spec("hemat")]}, headers=operator).json()["data"]
    assert len(runs) == 2 and runs[0]["compare_group_id"] == runs[1]["compare_group_id"]
    assert db.analysis_runs.count_documents({"status": "queued"}) == 2
    assert db.audit_log.count_documents({"action": "run.create"}) == 2
    reserved = -sum(r["millicredits"] for r in db.credit_ledger.find({"type": "reservation"}))
    assert reserved == round(8 * hours * MILLI) + round(4 * hours * MILLI)  # each run rounded on its own


def test_unknown_station_and_viewer_are_rejected(client, uploads):
    org = make_org()
    operator = member(client, org, "opi", "operator")
    data = client.post("/api/v1/runs/upload", files={"file": ("e.zip", miniseed_zip(stations=("ZZZ",)), "application/zip")},
                       headers=operator).json()["data"]
    assert data["unknown_stations"] == ["IA.ZZZ"]
    res = client.post("/api/v1/runs", json={"source_type": "upload", "inputs": {"upload_id": data["upload_id"]},
                                            "spec": preset_spec("standard")}, headers=operator)
    assert res.json()["code"] == "UNKNOWN_STATIONS"
    viewer = member(client, org, "vera", "viewer")
    assert client.get("/api/v1/runs", headers=viewer).status_code == 403


def test_zip_path_traversal_is_rejected(client, uploads):
    org = make_org()
    operator = member(client, org, "opi", "operator")
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        archive.writestr("../../evil.mseed", b"x")
    res = client.post("/api/v1/runs/upload", files={"file": ("e.zip", out.getvalue(), "application/zip")}, headers=operator)
    assert res.status_code == 400 and "aman" in res.json()["message"]


def test_failed_run_is_refunded_once(client, uploads):
    from jobs.run import settle_runs

    org = make_org()
    billing_service.charge(db, org["_id"], 500 * MILLI, "workbench", ref="run_x", type_="reservation")
    db.analysis_runs.insert_one({"run_id": "run_x", "org_id": org["_id"], "status": "failed", "credits_reserved": 500 * MILLI})
    settle_runs(db)
    settle_runs(db)
    assert billing_service.balance(db, org["_id"])["left"] == 30_000 * MILLI


def test_run_waveform_results_and_delete(client, tmp_path, monkeypatch):
    import services.run_service as run_service

    monkeypatch.setattr(run_service, "RUNS_ROOT", str(tmp_path))
    org = make_org()
    operator = member(client, org, "opi", "operator")
    db.analysis_runs.insert_one({"run_id": "run_w", "org_id": org["_id"], "status": "done", "created_by": None,
                                 "spec": preset_spec("standard"), "created_at": billing_service.now()})
    folder = tmp_path / "run_w"
    folder.mkdir()
    stream = Stream([Trace(np.arange(6000, dtype="float32"), header={"network": "IA", "station": "AAA", "channel": f"BH{c}",
                                                                    "sampling_rate": 20, "starttime": UTCDateTime(0)}) for c in "ZNE"])
    stream.write(str(folder / "input.mseed"), format="MSEED")
    traces = client.get("/api/v1/runs/run_w/waveform", headers=operator).json()["data"]
    z = traces[0]["components"]["Z"]
    assert traces[0]["station"] == "IA.AAA" and len(z["data"]) <= 2 * run_service.MAX_WAVEFORM_POINTS
    assert max(z["data"]) == 5999  # the peak survives the reduction
    mag = db.magnitude.insert_one({"type": "Mw", "value": 4.4, "run_id": "run_w"}).inserted_id
    db.event.insert_one({"run_id": "run_w", "source": "sandbox", "org_ids": [org["_id"]], "magnitude_ids": [mag]})
    events = client.get("/api/v1/runs/run_w/results", headers=operator).json()["data"]["event"]
    assert events[0]["magnitudes"][0]["value"] == 4.4
    admin = member(client, org, "adm", "org_admin")
    assert client.delete("/api/v1/runs/run_w", headers=admin).status_code == 200
    assert not folder.exists() and db.magnitude.count_documents({"run_id": "run_w"}) == 0


def test_catalog_lists_each_tier_algorithm_and_fields(client):
    org = make_org()
    admin = member(client, org, "adm", "org_admin")
    catalog = client.get("/api/v1/pipeline/catalog", headers=admin).json()["data"]
    xh = catalog["stages"]["association"]["extra_high"]
    assert xh["status"] == "preview" and xh["algorithm"] == "dbscan_traveltime" and "association_score" in xh["fields"]
    assert catalog["stages"]["p_pick"]["low"]["fields"] == [] and "simulate_live" not in catalog
    assert "simulate_live" not in client.get("/api/v1/user/me", headers=admin).json()["data"]


def test_sandbox_results_stay_out_of_live_views(client):
    org = make_org()
    headers = member(client, org, "ana", "operator")
    sid = station("AAA")
    db.pick.insert_one({"station_id": sid, "timestamp": billing_service.now(), "org_ids": [org["_id"]], "source": "sandbox", "run_id": "run_y"})
    db.pick.insert_one({"station_id": sid, "timestamp": billing_service.now(), "org_ids": [org["_id"]], "source": "live"})
    db.pick.insert_one({"station_id": sid, "timestamp": billing_service.now(), "org_ids": ["other"], "source": "live"})
    picks = client.get("/api/v1/pick/getall", headers=headers).json()["data"]
    assert len(picks) == 1 and picks[0]["source"] == "live"
