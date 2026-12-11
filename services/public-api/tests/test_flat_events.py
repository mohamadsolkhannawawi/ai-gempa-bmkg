"""The public feed reads the flat events LocMag writes (no `origin` documents)."""
import sys
from datetime import datetime
from pathlib import Path

import mongomock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from services.auto_gempa_service import get_auto_gempa_service  # noqa: E402
from services.gempa_terkini_service import get_gempa_terkini_service  # noqa: E402


def flat_event(db, name, when, mags, source="live"):
    ids = [db.magnitude.insert_one({"type": t, "value": v}).inserted_id for t, v in mags]
    db.event.insert_one({"_id": f"e-{name}", "name": name, "origin_time": when, "latitude": -0.7, "longitude": 119.9,
                         "depth": 12.4, "magnitude_ids": ids, "source": source, "org_ids": ["org"]})


def test_auto_gempa_reads_flat_event_and_prefers_mlv():
    db = mongomock.MongoClient().db
    flat_event(db, "old", datetime(2026, 12, 1), [("Mw", 4.0)])
    flat_event(db, "new", datetime(2026, 12, 2, 3, 4, 5), [("Mw", 6.1), ("MLv", 5.8)])
    flat_event(db, "run", datetime(2026, 12, 3), [("Mw", 7.0)], source="sandbox")

    gempa = get_auto_gempa_service(db, "json")["Infogempa"]["gempa"]
    assert gempa["Magnitude"] == "5.8" and gempa["Kedalaman"] == "12 km"
    assert gempa["Tanggal"] == "2026-12-02" and gempa["Jam"] == "10:04:05 WIB"
    assert gempa["Lintang"] == "0.7 LS" and gempa["Bujur"] == "119.9 BT"
    assert "<Magnitude>5.8</Magnitude>" in get_auto_gempa_service(db, "xml")


def test_gempa_terkini_takes_any_magnitude_type_above_five():
    db = mongomock.MongoClient().db
    flat_event(db, "small", datetime(2026, 12, 1), [("Mw", 4.9)])
    flat_event(db, "big", datetime(2026, 12, 2), [("Mw", 5.4)])

    gempa = get_gempa_terkini_service(db, "json")["Infogempa"]["gempa"]
    assert [g["Magnitude"] for g in gempa] == ["5.4"]


def test_empty_db_gives_no_data_instead_of_error():
    db = mongomock.MongoClient().db
    assert get_auto_gempa_service(db, "json")["status"] is False
    assert get_gempa_terkini_service(db, "json") == {"Infogempa": {"gempa": []}}


def test_missing_or_unknown_format_falls_back_to_json():
    db = mongomock.MongoClient().db
    flat_event(db, "one", datetime(2026, 12, 2), [("Mw", 5.4)])

    for fmt in (None, "", "csv"):
        assert get_auto_gempa_service(db, fmt)["Infogempa"]["gempa"]["Magnitude"] == "5.4"
        assert len(get_gempa_terkini_service(db, fmt)["Infogempa"]["gempa"]) == 1
