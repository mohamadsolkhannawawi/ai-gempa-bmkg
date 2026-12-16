"""Workbench CSV imports share pick IDs within one run, including the cluster messages."""
import json
import os
import sys
from pathlib import Path
from unittest.mock import Mock

import mongomock
import pytest
from bson import ObjectId
from obspy import Stream

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "services" / "runner"), str(ROOT / "ai" / "shared")]
os.environ.setdefault("database_name", "test")

import runner  # noqa: E402


@pytest.fixture
def uploaded(tmp_path, monkeypatch):
    db = mongomock.MongoClient().test
    db.station.insert_many([{"network": network, "code": "ABC"} for network in ("GE", "IA")])
    monkeypatch.setattr(runner, "db", db)
    monkeypatch.setattr(runner, "producer", Mock())
    monkeypatch.setattr(runner.time, "sleep", lambda seconds: None)
    return {"_id": ObjectId(), "org_id": ObjectId(), "run_id": "first", "inputs": {"dir": str(tmp_path)},
            "spec": {"p_pick": {"enabled": False}, "association": {"enabled": False},
                     "locmag": {"enabled": True, "tier": "medium"}}}


def sent(topic):
    return [json.loads(call.args[1]) for call in runner.producer.send.call_args_list if call.args[0] == topic]


def test_publish_reuses_pick_ids_in_clusters_and_arrival_requests(uploaded, tmp_path):
    uploaded["spec"]["phase_arrival"] = {"enabled": True, "tier": "medium"}
    (tmp_path / "picks.csv").write_text(
        "network,station,phase,time_utc\n"
        "GE,ABC,P,2018-09-28T10:03:12.590000Z\n"
        "IA,ABC,P,2018-09-28T10:03:12.59Z\n"
        "IA,ABC,P,2018-09-28T10:03:12.590Z\n"
        "IA,ABC,S,2018-09-28T10:03:40Z\n", encoding="utf-8")
    (tmp_path / "clusters.csv").write_text(
        "cluster_id,network,station,phase,time_utc\n"
        "1,GE,ABC,P,2018-09-28T10:03:12.59Z\n"
        "1,IA,ABC,P,2018-09-28T10:03:12.590000Z\n"
        "1,GE,ABC,P,2018-09-28T10:03:12.590Z\n"
        "1,GE,ABC,P,2018-09-28T10:03:15Z\n"
        "2,GE,ABC,P,2018-09-28T10:03:15Z\n", encoding="utf-8")

    runner.publish(uploaded, Stream())

    pick_ids = [msg["picks"][0]["_id"] for msg in sent(runner.PICK_TOPIC)]
    assert len(set(pick_ids)) == len(pick_ids) == 2
    assert [msg["pick_id"] for msg in sent(runner.ARRIVAL_WAVEFORM_TOPIC)] == pick_ids
    first, second = [msg[0] for msg in sent(runner.CLUSTER_TOPIC)]
    ids = [p["_id"] for p in first["picks"]]
    assert ids[:2] == pick_ids
    assert len(set(ids)) == len(ids) == runner.db.pick.count_documents({}) == 3
    assert second["picks"][0]["_id"] == ids[2]
    stored = runner.db.cluster.find_one({"_id": ObjectId(first["_id"])})
    assert stored["pick_ids"] == [ObjectId(value) for value in ids]
    assert first["n_stations"] == stored["n_stations"] == 2
    assert stored["execution_meta"]["stages_skipped"] == ["p_pick", "association"]
    for pick in runner.db.pick.find():
        assert pick["external"] and pick["execution_meta"]["run_id"] == "first"


def test_cluster_only_import_is_scoped_to_each_run(uploaded, tmp_path):
    uploaded["spec"]["p_pick"] = {"enabled": True, "tier": "medium"}
    (tmp_path / "clusters.csv").write_text(
        "cluster_id,network,station,phase,time_utc\n"
        "1,GE,ABC,P,2018-09-28T10:03:12Z\n", encoding="utf-8")
    for name in ("first", "second"):
        runner.publish({**uploaded, "_id": ObjectId(), "run_id": name}, Stream())
        pick = runner.db.pick.find_one({"run_id": name})
        cluster = runner.db.cluster.find_one({"run_id": name})
        assert cluster["pick_ids"] == [pick["_id"]]
        assert pick["execution_meta"]["run_id"] == cluster["execution_meta"]["run_id"] == name
    assert runner.db.pick.count_documents({}) == 2
    assert not sent(runner.PICK_TOPIC)
