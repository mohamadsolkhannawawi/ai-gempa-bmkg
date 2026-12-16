#!/usr/bin/env python3
"""Create the MongoDB indexes the API and AI workers rely on. Safe to run on every start."""
import os

from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.errors import OperationFailure

INDEXES = {
    # p-pick looks up the station of every waveform chunk; the seed upserts by these keys
    "station": [[("network", ASCENDING), ("code", ASCENDING)]],
    "pick": [[("station_id", ASCENDING), ("timestamp", DESCENDING)],
             [("org_ids", ASCENDING), ("source", ASCENDING), ("timestamp", DESCENDING)], [("run_id", ASCENDING)]],
    "arrival": [[("station_id", ASCENDING), ("timestamp", DESCENDING)], [("pick_source_id", ASCENDING)],
                [("org_ids", ASCENDING), ("source", ASCENDING), ("timestamp", DESCENDING)], [("run_id", ASCENDING)]],
    "cluster": [[("org_ids", ASCENDING), ("source", ASCENDING), ("created_at", DESCENDING)], [("run_id", ASCENDING)]],
    "event": [[("created_at", DESCENDING)],
              [("org_ids", ASCENDING), ("source", ASCENDING), ("created_at", DESCENDING)], [("run_id", ASCENDING)]],
    # organizations, billing and pipeline (DESIGN §3.3)
    "organizations": [[("slug", ASCENDING)]],
    "org_stations": [[("org_id", ASCENDING), ("station_id", ASCENDING)]],
    "invites": [[("token_hash", ASCENDING)]],
    "subscriptions": [[("org_id", ASCENDING)]],
    "pipeline_profiles": [[("org_id", ASCENDING), ("active", ASCENDING)]],
    "pipeline_lanes": [[("lane_id", ASCENDING)]],
    "credit_ledger": [[("org_id", ASCENDING), ("bucket", ASCENDING), ("period", ASCENDING)], [("ref", ASCENDING)]],
    "usage_minutes": [[("org_id", ASCENDING), ("charged", ASCENDING)], [("charged", ASCENDING), ("hour", ASCENDING)]],
    "subscription_events": [[("org_id", ASCENDING), ("at", DESCENDING)]],
    "invoices": [[("org_id", ASCENDING), ("status", ASCENDING)]],
    "analysis_runs": [[("org_id", ASCENDING), ("created_at", DESCENDING)], [("status", ASCENDING)]],
    "notifications": [[("org_id", ASCENDING), ("at", DESCENDING)]],
    "audit_log": [[("org_id", ASCENDING), ("at", DESCENDING)]],
}

# One invoice per quote, unique invoice numbers, and a gap-free audit chain (DESIGN §3.3)
UNIQUE = {
    "invoices": [[("quote_id", ASCENDING)], [("number", ASCENDING)]],
    "audit_log": [[("seq", ASCENDING)]],
}


def ensure_indexes(db):
    for collection, keys_list in INDEXES.items():
        for keys in keys_list:
            db[collection].create_index(keys)
    for collection, keys_list in UNIQUE.items():
        for keys in keys_list:
            try:
                db[collection].create_index(keys, unique=True)
            except OperationFailure as exc:  # old duplicates: keep starting, report them
                print(f"[indexes] {collection} {keys} is not unique yet ({exc}); creating a plain index")
                db[collection].create_index(keys)
    # failed-login counters of usernames nobody touched for a day are dropped
    db["login_attempts"].create_index([("updated_at", ASCENDING)], expireAfterSeconds=86400)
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
