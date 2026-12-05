#!/usr/bin/env python3
"""Demo organizations and accounts (PRD D9). Runs only when SEED_DEMO_PASSWORD is set; safe to
run on every start: existing organizations and users are left as they are.

    BMKG Demo  (plan Pro):    demo_admin (org_admin), demo_operator (operator), demo_viewer (viewer)
    Org Gratis (plan Gratis): gratis_admin (org_admin)

Every account uses SEED_DEMO_PASSWORD. Each organization gets the first stations of the catalog;
the default organization (Seisra Default) gets every seeded station."""
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from configuration.database import get_db  # noqa: E402
from repositories.user_repository import user_register_repository  # noqa: E402
from services import billing_service  # noqa: E402  (registers the new-organization hooks)
from services.lane_service import sync_lanes  # noqa: E402
from services.org_service import create_org, ensure_default_org  # noqa: E402
from services.user_service import pwd_context  # noqa: E402
from utils.util import get_password_hash  # noqa: E402

ORGS = [
    {"name": "BMKG Demo", "plan": "pro", "stations": 5,
     "users": [("demo_admin", "org_admin"), ("demo_operator", "operator"), ("demo_viewer", "viewer")]},
    {"name": "Org Gratis", "plan": None, "stations": 3, "users": [("gratis_admin", "org_admin")]},
]


def seed(db, password: str) -> list:
    created = []
    station_ids = [s["_id"] for s in db.station.find({"owner_org_id": None}).sort([("network", 1), ("code", 1)])]
    for spec in ORGS:
        org = db.organizations.find_one({"name": spec["name"]})
        if org is None:
            org = create_org(db, spec["name"])  # hook: free plan + default Standard pipeline
            if spec["plan"]:
                billing_service.assign_plan(db, org["_id"], spec["plan"])
            for station_id in station_ids[: spec["stations"]]:
                db.org_stations.update_one(
                    {"org_id": org["_id"], "station_id": station_id},
                    {"$setOnInsert": {"enabled": True, "added_at": datetime.now(timezone.utc)}},
                    upsert=True,
                )
            created.append(spec["name"])
        for username, role in spec["users"]:
            if db.user.find_one({"username": username}):
                continue
            user_register_repository(db, username, get_password_hash(pwd_context, password), "Indonesia",
                                     org["_id"], role, email_verified=True)
            created.append(username)
    # The pre-existing organization (admin, superadmin) follows every seeded station, so Trace
    # shows live waveforms for the whole catalog; $setOnInsert keeps stations switched off by hand.
    default_org = ensure_default_org(db)
    for station in db.station.find({"seeded": True}, {"_id": 1}):
        db.org_stations.update_one(
            {"org_id": default_org["_id"], "station_id": station["_id"]},
            {"$setOnInsert": {"enabled": True, "added_at": datetime.now(timezone.utc)}},
            upsert=True,
        )
    sync_lanes(db)
    return created


if __name__ == "__main__":
    password = os.getenv("SEED_DEMO_PASSWORD", "").strip()
    if not password:
        print("[seed-demo] SEED_DEMO_PASSWORD empty: skipped")
        sys.exit(0)
    if len(password) < 8:
        print("[seed-demo] SEED_DEMO_PASSWORD must be at least 8 characters: skipped")
        sys.exit(0)
    print(f"[seed-demo] created: {seed(get_db(), password) or 'nothing (already there)'}")
