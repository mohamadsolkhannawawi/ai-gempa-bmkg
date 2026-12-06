# Public feed: live results only, never Workbench (sandbox) runs.
LIVE_ONLY = {"source": {"$ne": "sandbox"}}

# LocMag writes these on the event itself; legacy events keep them in the preferred origin.
LOCATION_FIELDS = ("origin_time", "latitude", "longitude", "depth", "magnitude_ids")


def live_events(db, extra_match=None):
    """Live events newest origin first, flattened, each with its `magnitudes` looked up."""
    return db.event.aggregate([
        {"$match": LIVE_ONLY},
        {
            "$lookup": {
                "from": "origin",
                "localField": "preferred_origin_id",
                "foreignField": "_id",
                "as": "origin_data"
            }
        },
        {"$unwind": {"path": "$origin_data", "preserveNullAndEmptyArrays": True}},
        {"$addFields": {f: {"$ifNull": [f"${f}", f"$origin_data.{f}"]} for f in LOCATION_FIELDS}},
        {"$match": {"origin_time": {"$ne": None}, "latitude": {"$ne": None}, "longitude": {"$ne": None}}},
        {
            "$lookup": {
                "from": "magnitude",
                "localField": "magnitude_ids",
                "foreignField": "_id",
                "as": "magnitudes"
            }
        },
        {"$match": {"magnitudes": {"$ne": []}, **(extra_match or {})}},
        {"$sort": {"origin_time": -1}},
    ])


def preferred_magnitude(event):
    """MLv when the event has one, else its first magnitude (LocMag writes Mw)."""
    return next((m for m in event["magnitudes"] if m.get("type") == "MLv"), event["magnitudes"][0])


def get_auto_gempa_repo(db):
    event_data = next(iter(live_events(db)), None)
    if event_data:
        event_data["magnitude"] = preferred_magnitude(event_data)
    return event_data
