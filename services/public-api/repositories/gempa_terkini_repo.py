from repositories.auto_gempa_repo import live_events, preferred_magnitude

FEED_SIZE = 15
MIN_MAGNITUDE = 5.0


def get_gempa_terkini_repo(db):
    """The latest live events whose shown magnitude (any type) is above MIN_MAGNITUDE."""
    events = []
    for event in live_events(db, {"magnitudes.value": {"$gt": MIN_MAGNITUDE}}):
        event["magnitude"] = preferred_magnitude(event)
        if event["magnitude"].get("value", 0) > MIN_MAGNITUDE:
            events.append(event)
            if len(events) == FEED_SIZE:
                break
    return events
