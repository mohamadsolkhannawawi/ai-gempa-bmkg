#!/usr/bin/env python3
"""Create the MongoDB indexes the API and AI workers rely on. Safe to run on every start."""
import os

from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.errors import OperationFailure

INDEXES = {
    # p-pick looks up the station of every waveform chunk; the seed upserts by these keys
    "station": [[("network", ASCENDING), ("code", ASCENDING)]],
    "pick": [[("station_id", ASCENDING), ("timestamp", DESCENDING)]],
    "arrival": [[("station_id", ASCENDING), ("timestamp", DESCENDING)], [("pick_source_id", ASCENDING)]],
    "event": [[("created_at", DESCENDING)]],
}


def ensure_indexes(db):
    for collection, keys_list in INDEXES.items():
        for keys in keys_list:
            db[collection].create_index(keys)
    try:
        db["user"].create_index([("username", ASCENDING)], unique=True)
    except OperationFailure as exc:  # existing duplicate usernames: keep starting, index without uniqueness
        print(f"[indexes] username is not unique yet ({exc}); creating a plain index")
        db["user"].create_index([("username", ASCENDING)])


if __name__ == "__main__":
    client = MongoClient(
        host=os.getenv("database_host", "mongodb"), port=int(os.getenv("database_port", "27017"))
    )
    ensure_indexes(client[os.getenv("database_name", "sispro-tews")])
    print("[indexes] done")
