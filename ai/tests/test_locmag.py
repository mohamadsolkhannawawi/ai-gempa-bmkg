import json
from types import SimpleNamespace

from bson import ObjectId

from conftest import load_worker

locmag = load_worker("locmag/locmag_consumer.py", "locmag_consumer")


def cluster_message(cluster_id, pick_id):
    """The exact shape association_consumer.consume_pick sends to the cluster topic."""
    clusters = [
        {
            "_id": cluster_id,
            "origin_time": ["2026-12-04T01:00:00.000000Z"],
            "rank": 1,
            "picks": [{"_id": pick_id, "network": "IA", "station": "MNAI", "timestamp": "2026-12-04T01:00:10.000000Z"}],
            "modified_by": None,
        }
    ]
    return SimpleNamespace(value=json.dumps(clusters).encode())


def test_cluster_from_association_produces_event(monkeypatch):
    cluster_id, pick_id, arrival_id = str(ObjectId()), str(ObjectId()), str(ObjectId())
    locmag.redis_client.set(
        f"arrival_pick:{pick_id}",
        json.dumps({"waveform": {"Z": [0.0] * 160}, "picks": [{"_id": arrival_id, "type": "P"}]}),
    )
    fake_event = {"magnitudes": [{"type": "Mw", "value": 4.6, "modified_by": None}], "latitude": -8.4}
    monkeypatch.setattr(locmag, "modeling", lambda cluster, arrivals: dict(fake_event, cluster=cluster))

    locmag.process_cluster(cluster_message(cluster_id, pick_id))

    saved = locmag.event_col.find_one()
    assert saved is not None
    assert saved["cluster"] == ObjectId(cluster_id)
    assert locmag.producer.sent and locmag.producer.sent[-1][0] == "event"


def test_expired_cluster_is_ignored():
    assert locmag.check_cluster(cluster_id=str(ObjectId())) is None
