"""/event/getall and /event/getdetail read the flat events LocMag writes (no `origin` documents)."""
from datetime import datetime

from bson import ObjectId

from conftest import db, make_org, member

WHEN = datetime(2026, 12, 1, 3, 0, 0)
RANGE = {"page": 1, "total_per_page": 10, "start_date": "2026-11-30T00:00:00.000Z", "end_date": "2026-12-02T00:00:00.000Z"}


def flat_event(org_id, source="live", arrival_source="phase_arrival", **extra):
    """An event as ai/locmag/locmag_consumer.py stores it, with its station, pick and arrivals."""
    station = db.station.insert_one({"network": "IA", "code": "AAA", "latitude": -1.0, "longitude": 120.0}).inserted_id
    pick = db.pick.insert_one({"station_id": station, "timestamp": WHEN, "org_ids": [org_id], "source": source}).inserted_id
    arrival_ids = []
    if arrival_source == "phase_arrival":
        arrival_ids = [db.arrival.insert_one({"pick_source_id": pick, "station_id": station, "timestamp": WHEN,
                                              "phase_type": phase, "org_ids": [org_id], "source": source}).inserted_id
                       for phase in ("P", "S")]
        arrivals = [{"_id": str(a), "timestamp": str(WHEN), "type": p} for a, p in zip(arrival_ids, "PS")]
    else:
        arrivals = [{"_id": str(pick), "timestamp": str(WHEN), "type": "P", "arrival_source": "p_pick"}]
    mag = db.magnitude.insert_one({"type": "Mw", "value": 4.6, "modified_by": None}).inserted_id
    return db.event.insert_one({
        "name": "Earthquake 2026-12-01T03:00:00", "cluster": ObjectId(), "arrivals": arrivals,
        "arrival_source": arrival_source, "longitude": 120.1, "latitude": -1.2, "depth": 10.0, "modified_by": None,
        "origin_time": WHEN, "arrival_ids": arrival_ids, "magnitude_ids": [mag], "created_at": WHEN,
        "org_ids": [org_id], "source": source, "run_id": None, "lane_id": "lane-1",
        "execution_meta": {"tiers": {"locmag": "medium"}}, **extra,
    }).inserted_id


def test_getall_returns_flat_events_with_magnitudes_scoped_to_live_org(client):
    org, other = make_org(), make_org("Org B")
    headers = member(client, org, "ana", "operator")
    mine = flat_event(org["_id"], erh_km=1.5)
    flat_event(org["_id"], source="sandbox")
    flat_event(other["_id"])

    body = client.get("/api/v1/event/getall", params=RANGE, headers=headers).json()
    assert body["status"] is True and body["total"] == 1
    [event] = body["data"]
    assert event["_id"] == str(mine) and event["latitude"] == -1.2 and event["erh_km"] == 1.5
    assert [(m["type"], m["value"]) for m in event["magnitudes"]] == [("Mw", 4.6)]
    assert event["cluster_detail"][0]["origin_time"] == WHEN.isoformat()
    assert event["execution_meta"]["tiers"]["locmag"] == "medium"


def test_getall_keeps_legacy_origin_events_and_date_filter(client):
    org = make_org()
    headers = member(client, org, "ana", "operator")
    mag = db.magnitude.insert_one({"type": "MLv", "value": 5.1}).inserted_id
    origin = db.origin.insert_one({"origin_time": WHEN, "latitude": -3.0, "longitude": 128.0, "depth": 20.0,
                                   "magnitude_ids": [mag], "arrival_ids": []}).inserted_id
    db.event.insert_one({"name": "legacy", "preferred_origin_id": origin, "origin_ids": [origin], "created_at": WHEN,
                         "org_ids": [org["_id"]], "source": "live"})
    db.event.insert_one({"name": "too old", "created_at": datetime(2026, 1, 1), "org_ids": [org["_id"]], "source": "live"})

    [event] = client.get("/api/v1/event/getall", params=RANGE, headers=headers).json()["data"]
    assert event["name"] == "legacy" and event["latitude"] == -3.0 and event["magnitudes"][0]["value"] == 5.1


def test_getall_hides_auto_event_the_user_corrected(client):
    org = make_org()
    headers = member(client, org, "ana", "operator")
    user_id = db.user.find_one({"username": "ana"})["_id"]
    auto = flat_event(org["_id"])
    corrected = flat_event(org["_id"], modified_by=user_id, event_auto_ref_id=auto)
    ids = [e["_id"] for e in client.get("/api/v1/event/getall", params=RANGE, headers=headers).json()["data"]]
    assert ids == [str(corrected)]


def test_getdetail_joins_arrivals_with_pick_and_station(client):
    org = make_org()
    headers = member(client, org, "ana", "operator")
    for arrival_source, phases in (("phase_arrival", ["P", "S"]), ("p_pick", ["P"])):
        event_id = flat_event(org["_id"], arrival_source=arrival_source)
        event = client.get("/api/v1/event/getdetail", params={"event_id": str(event_id)}, headers=headers).json()["data"]
        assert event["magnitudes"][0]["type"] == "Mw" and event["cluster_detail"][0]["origin_time"]
        assert sorted(a["phase_type"] for a in event["arrivals"]) == phases
        assert all(a["pick_details"]["_id"] and a["station_details"]["code"] == "AAA" for a in event["arrivals"])


def test_getdetail_of_hidden_or_unknown_event_is_404(client):
    org, other = make_org(), make_org("Org B")
    headers = member(client, org, "ana", "operator")
    for event_id in (str(flat_event(other["_id"])), str(flat_event(org["_id"], source="sandbox")), "not-an-id"):
        assert client.get("/api/v1/event/getdetail", params={"event_id": event_id}, headers=headers).status_code == 404
