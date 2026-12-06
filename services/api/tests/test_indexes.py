from conftest import db
from scripts.ensure_indexes import ensure_indexes


def test_indexes_are_created_and_rerun_safely():
    ensure_indexes(db)
    ensure_indexes(db)
    assert "network_1_code_1" in db.station.index_information()
    assert "station_id_1_timestamp_-1" in db.pick.index_information()
    assert db.user.index_information()["username_1"].get("unique") is True
    assert db.invoices.index_information()["quote_id_1"].get("unique") is True
    assert db.invoices.index_information()["number_1"].get("unique") is True
    assert db.audit_log.index_information()["seq_1"].get("unique") is True


def test_duplicate_usernames_do_not_block_startup():
    db.user.insert_many([{"username": "dup"}, {"username": "dup"}])
    ensure_indexes(db)
    assert "username_1" in db.user.index_information()
