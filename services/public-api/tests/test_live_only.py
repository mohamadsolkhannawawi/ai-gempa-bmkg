"""The public feed must never return Workbench (sandbox) results."""
import sys
from datetime import datetime
from pathlib import Path

import mongomock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from repositories.auto_gempa_repo import get_auto_gempa_repo  # noqa: E402
from repositories.gempa_terkini_repo import get_gempa_terkini_repo  # noqa: E402


def seed(db, name, source, when):
    db.magnitude.insert_one({"_id": f"m-{name}", "type": "MLv", "value": 6.0})
    db.origin.insert_one({"_id": f"o-{name}", "origin_time": when, "latitude": -2.0, "longitude": 120.0, "depth": 10.0,
                          "magnitude_ids": [f"m-{name}"], "arrival_ids": []})
    db.event.insert_one({"_id": f"e-{name}", "preferred_origin_id": f"o-{name}", "source": source})


def test_feeds_skip_sandbox_events():
    db = mongomock.MongoClient().db
    seed(db, "live", "live", datetime(2026, 12, 1))
    seed(db, "run", "sandbox", datetime(2026, 12, 2))  # newer, but from a Workbench run

    assert get_auto_gempa_repo(db)["_id"] == "e-live"
    assert [e["_id"] for e in get_gempa_terkini_repo(db)] == ["e-live"]


def test_empty_feed_returns_none():
    assert get_auto_gempa_repo(mongomock.MongoClient().db) is None
