from functools import lru_cache
from obspy.geodetics import FlinnEngdahl
from bson.objectid import ObjectId
from datetime import datetime, timezone
from dateutil import parser


ORIGIN_FIELDS = ("longitude", "latitude", "depth", "origin_time", "magnitude_ids", "arrival_ids")


def _as_object_id(value):
    return ObjectId(value) if isinstance(value, str) and ObjectId.is_valid(value) else value


def _to_utc_naive(value):
    """Mongo stores naive UTC datetimes; an aware bound ('...Z') is compared in UTC."""
    if isinstance(value, str):
        value = parser.parse(value)
    if value.tzinfo is not None:
        value = value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


@lru_cache(maxsize=1)
def _regions():
    return FlinnEngdahl()


def fill_region(event):
    if event.get("region") or event.get("sub_region"):
        return
    try:
        lon, lat = float(event["longitude"]), float(event["latitude"])
    except (KeyError, TypeError, ValueError):
        return
    if -180 <= lon <= 180 and -90 <= lat <= 90:
        event["region"] = _regions().get_region(lon, lat)


def _flatten_events(db, events):
    """Give every event the flat shape LocMag writes (DESIGN §4.6) plus `magnitudes` and
    `cluster_detail`. Legacy events keep their location in the preferred `origin`; its
    fields fill in only what the event itself lacks."""
    for event in events:
        if event.get("preferred_origin_id") is not None and "latitude" not in event:
            origin = db["origin"].find_one({"_id": event["preferred_origin_id"]}) or {}
            for field in ORIGIN_FIELDS:
                if field not in event and field in origin:
                    event[field] = origin[field]
        fill_region(event)
    ids = [m for e in events for m in e.get("magnitude_ids") or []]
    magnitudes = {m["_id"]: m for m in db["magnitude"].find({"_id": {"$in": ids}})} if ids else {}
    for event in events:
        event["magnitudes"] = [magnitudes[m] for m in event.get("magnitude_ids") or [] if m in magnitudes]
        if event.get("origin_time") is not None:  # the UI reads the origin time from cluster_detail[0]
            event["cluster_detail"] = [{"_id": event.get("cluster"), "origin_time": event["origin_time"]}]
    return events


def _detail_arrivals(db, event):
    """Arrivals with their pick and station, as the detail and Origin Locator pages read them."""
    if event.get("arrival_ids"):
        arrivals = list(db["arrival"].find({"_id": {"$in": event["arrival_ids"]}}))
    else:  # Phase Arrival off: the event embeds the P picks themselves (arrival_source p_pick)
        arrivals = [
            {"_id": a.get("_id"), "pick_source_id": _as_object_id(a.get("_id")), "timestamp": a.get("timestamp"),
             "phase_type": a.get("type", "P"), "arrival_source": a.get("arrival_source")}
            for a in event.get("arrivals") or []
        ]
    pick_ids = [a.get("pick_source_id") for a in arrivals if a.get("pick_source_id") is not None]
    picks = {p["_id"]: p for p in db["pick"].find({"_id": {"$in": pick_ids}})} if pick_ids else {}
    for a in arrivals:
        pick = picks.get(a.get("pick_source_id"))
        a["pick_details"] = pick or {"_id": a.get("pick_source_id")}
        a.setdefault("station_id", pick.get("station_id") if pick else None)
    station_ids = list({a["station_id"] for a in arrivals if a.get("station_id") is not None})
    stations = {s["_id"]: s for s in db["station"].find({"_id": {"$in": station_ids}})} if station_ids else {}
    out = []
    for a in arrivals:
        if a["station_id"] in stations:  # the map draws every arrival at its station
            a["station_details"] = stations[a["station_id"]]
            out.append(a)
    return out


def event_find_by_id_repository(db, event_id):
    """One event visible through `db` (scoped), flattened, with arrivals; None if not found."""
    if not ObjectId.is_valid(event_id):
        return None
    event = db["event"].find_one({"_id": ObjectId(event_id)})
    if event is None:
        return None
    _flatten_events(db, [event])
    event["arrivals"] = _detail_arrivals(db, event)
    return event


def event_find_all_repository(db, page, page_size, start_date, end_date, user_id=None):
    """A page of events (newest first) and the total count matching the filter."""
    event_collection = db["event"]

    skip = page_size * (page - 1)

    start_date = _to_utc_naive(start_date)
    end_date = _to_utc_naive(end_date)

    query = {"created_at": {"$gte": start_date, "$lte": end_date}}
    if user_id is not None and ObjectId.is_valid(user_id):
        # Auto events this user corrected are replaced by the corrected copy
        excluded_auto_events = [
            _as_object_id(e["event_auto_ref_id"])
            for e in event_collection.find({"modified_by": ObjectId(user_id)}, {"event_auto_ref_id": 1, "_id": 0})
            if e.get("event_auto_ref_id")
        ]
        if excluded_auto_events:
            query["_id"] = {"$nin": excluded_auto_events}

    total = event_collection.count_documents(query)
    events = list(event_collection.find(query).sort("created_at", -1).skip(skip).limit(page_size))
    return _flatten_events(db, events), total


def event_find_all_between_date_repository(db, start_date, end_date):
    # Select your collection
    event_collection = db["event"]
    query = {"created_at": {"$gte": start_date, "$lte": end_date}}
    # skip = page_size * (page - 1)

    skip = 0
    page_size = 10
    # Combine the query with the aggregation pipeline
    pipeline = [
        {"$match": query},  # Apply the query as the first stage
        {
            "$lookup": {
                "from": "origin",
                "localField": "preferred_origin_id",
                "foreignField": "_id",
                "as": "origins",
            }
        },
        {
            "$unwind": "$origins"  # Unwind the origins array to handle each element individually
        },
        {
            "$lookup": {
                "from": "magnitude",
                "localField": "origins.magnitude_ids",
                "foreignField": "_id",
                "as": "origins.magnitudes",
            }
        },
        {"$sort": {"created_at": -1}},  # Sort by created_at in descending order
        {"$skip": skip},  # Skip the first 'skip' records
        {"$limit": page_size},  # Limit the number of records
    ]

    # Execute the aggregation pipeline
    for event in event_collection.aggregate(pipeline):
        if not event.get("region") and not event.get("sub_region"):
            origin = event.get("origins") or {}
            fill_region(origin)
            if origin.get("region"):
                event["region"] = origin["region"]
        yield event


def event_update_by_event_id_repository(db, event_id, station_id, phase, timestamp):
    event_collection = db["event"]
    document = event_collection.update_one(
        {"_id": ObjectId(event_id)},  # Query
        {"$set": {"station_id": station_id, "phase": phase, "timestamp": timestamp}},
    )  # Update
    return document
