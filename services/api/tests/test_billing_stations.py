"""F2.6-F2.10: credit ledger, quotes and invoices, organization stations."""
from datetime import timedelta
from unittest.mock import Mock
from urllib.parse import urlparse

import pytest
from obspy.clients import fdsn

from conftest import db, make_org, member
from services import billing_service
from services.pricing_service import MILLI


def admin_header(client, admin_token):
    return {"Authorization": f"Bearer {admin_token}"}


def test_new_org_gets_free_plan_credits_and_ledger_balances():
    org = make_org()
    bal = billing_service.balance(db, org["_id"])
    assert bal["plan_left"] == 30_000 * MILLI and not bal["exhausted"]
    billing_service.charge(db, org["_id"], 1_000 * MILLI, "live")
    bal = billing_service.balance(db, org["_id"])
    assert bal["plan_left"] == 29_000 * MILLI and bal["used"] == 1_000 * MILLI
    total = sum(r["millicredits"] for r in db.credit_ledger.find({"org_id": org["_id"]}))
    assert total == bal["left"]


def test_usage_beyond_plan_draws_from_topup_then_exhausts():
    org = make_org()
    billing_service._apply_topup(db, org["_id"], 10_000, "test")
    billing_service.charge(db, org["_id"], 35_000 * MILLI, "live")
    bal = billing_service.balance(db, org["_id"])
    assert bal["plan_left"] == 0 and bal["topup_left"] == 5_000 * MILLI
    billing_service.charge(db, org["_id"], 6_000 * MILLI, "workbench")
    assert billing_service.balance(db, org["_id"])["exhausted"] is True


def test_period_rollover_grants_new_credits():
    org = make_org()
    billing_service.charge(db, org["_id"], 10_000 * MILLI, "live")
    past = billing_service.now() - timedelta(days=1)
    db.subscriptions.update_one({"org_id": org["_id"]}, {"$set": {"period_end": past, "period_start": past - timedelta(days=30)}})
    assert billing_service.balance(db, org["_id"])["plan_left"] == 30_000 * MILLI


def test_upgrade_via_invoice_starts_a_full_period(client, admin_token):
    org = make_org()
    admin = member(client, org, "adm", "org_admin")
    quote = client.post("/api/v1/billing/quote", json={"plan_id": "basic"}, headers=admin).json()["data"]
    assert quote["total_idr"] == 599_000
    invoice = client.post("/api/v1/billing/checkout", json={"quote_id": quote["quote_id"]}, headers=admin).json()["data"]
    assert invoice["status"] == "pending"
    assert client.post(f"/api/v1/billing/invoices/{invoice['_id']}/mark", json={"status": "paid"}, headers=admin).status_code == 403
    client.post(f"/api/v1/billing/invoices/{invoice['_id']}/mark", json={"status": "paid"}, headers=admin_header(client, admin_token))
    assert db.subscriptions.find_one({"org_id": org["_id"]})["plan_id"] == "basic"
    bal = billing_service.balance(db, org["_id"])
    assert bal["plan_left"] == 120_000 * MILLI  # full price, full credits, a new 30-day period


def test_downgrade_waits_for_next_period(client, admin_token):
    org = make_org()
    billing_service.assign_plan(db, org["_id"], "basic")
    admin = member(client, org, "adm", "org_admin")
    quote = client.post("/api/v1/billing/quote", json={"plan_id": "free"}, headers=admin).json()["data"]
    invoice = client.post("/api/v1/billing/checkout", json={"quote_id": quote["quote_id"]}, headers=admin).json()["data"]
    assert invoice["status"] == "paid"  # free plan: no payment needed
    sub = db.subscriptions.find_one({"org_id": org["_id"]})
    assert sub["plan_id"] == "basic" and sub["pending_plan_id"] == "free"


def test_quote_expired_and_catalog_changed(client):
    org = make_org()
    admin = member(client, org, "adm", "org_admin")
    quote = client.post("/api/v1/billing/quote", json={"topup_credits": 20_000}, headers=admin).json()["data"]
    assert quote["total_idr"] == 150_000
    db.quotes.update_one({"quote_id": quote["quote_id"]}, {"$set": {"expires_at": billing_service.now() - timedelta(minutes=1)}})
    res = client.post("/api/v1/billing/checkout", json={"quote_id": quote["quote_id"]}, headers=admin)
    assert res.json()["code"] == "QUOTE_EXPIRED"
    quote = client.post("/api/v1/billing/quote", json={"topup_credits": 10_000}, headers=admin).json()["data"]
    db.pricing_catalog.update_one({"stage": "p_pick", "tier": "low"}, {"$set": {"version": 99}})
    assert client.post("/api/v1/billing/checkout", json={"quote_id": quote["quote_id"]}, headers=admin).json()["code"] == "CATALOG_CHANGED"
    assert client.post("/api/v1/billing/quote", json={"topup_credits": 1234}, headers=admin).json()["code"] == "TOPUP_MULTIPLE_OF_10000"


def test_catalog_status_available_needs_a_model_card(client, admin_token):
    headers = admin_header(client, admin_token)
    billing_service.seed_catalog(db)
    res = client.put("/api/v1/admin/catalog/p_pick/high", json={"status": "available"}, headers=headers)
    assert res.json()["code"] == "MODEL_CARD_REQUIRED"
    client.post("/api/v1/admin/models", json={"stage": "p_pick", "tier": "high", "model_id": "cnn", "version": "1",
                                              "metrics": {"f1": 0.9}, "status": "available"}, headers=headers)
    assert client.put("/api/v1/admin/catalog/p_pick/high", json={"status": "available"}, headers=headers).json()["status"] is True


def station(code, owner=None):
    return db.station.insert_one({"code": code, "name": code, "network": "IA", "latitude": -7, "longitude": 110,
                                  "channel": ["BHZ"], "owner_org_id": owner}).inserted_id


def test_station_quota_and_catalog_visibility(client):
    org_a, org_b = make_org("A"), make_org("B")
    admin = member(client, org_a, "adm", "org_admin")
    shared = [station(f"S{i}") for i in range(6)]
    station("PRIV", owner=org_b["_id"])
    codes = [s["code"] for s in client.get("/api/v1/station/catalog", headers=admin).json()["data"]["stations"]]
    assert "PRIV" not in codes and len(codes) == 6
    for sid in shared[:5]:
        assert client.put(f"/api/v1/station/org/{sid}", json={"enabled": True}, headers=admin).status_code == 200
    res = client.put(f"/api/v1/station/org/{shared[5]}", json={"enabled": True}, headers=admin)
    assert res.status_code == 409 and res.json()["code"] == "STATION_QUOTA_EXCEEDED"
    assert len(client.get("/api/v1/station/org", headers=admin).json()["data"]) == 5


def test_org_admin_cannot_edit_shared_catalog(client):
    org = make_org()
    admin = member(client, org, "adm", "org_admin")
    sid = station("CAT")
    assert client.put(f"/api/v1/station/{sid}", json={"name": "x"}, headers=admin).status_code == 403


def test_import_preview_and_commit(client):
    org = make_org()
    admin = member(client, org, "adm", "org_admin")
    station("DUP")
    content = (
        "code,name,network,channel,longitude,latitude,elevation\n"
        "NEW1,Satu,IA,\"['BHZ','BHN']\",110,-7,10\n"
        "DUP,Ganda,IA,BHZ,110,-7,10\n"
        "BAD,Rusak,IA,BHZ,500,-7,10\n"
    )
    preview = client.post("/api/v1/station/import/preview", json={"format": "csv", "content": content}, headers=admin).json()["data"]
    assert [r["code"] for r in preview["valid"]] == ["NEW1"]
    assert preview["valid"][0]["channel"] == ["BHZ", "BHN"]
    assert [d["code"] for d in preview["duplicates"]] == ["DUP"]
    assert preview["errors"][0]["row"] == 3
    done = client.post("/api/v1/station/import/commit", json={"preview_id": preview["preview_id"]}, headers=admin).json()["data"]
    assert done == {"added": 1, "enabled": 1}
    assert db.station.find_one({"code": "NEW1"})["owner_org_id"] == org["_id"]


def test_connection_test_blocks_internal_hosts(client):
    org = make_org()
    admin = member(client, org, "adm", "org_admin")
    res = client.post("/api/v1/station/test-connection",
                      json={"network": "IA", "code": "X", "server_fdsn": "http://127.0.0.1:8080"}, headers=admin).json()["data"]
    assert res["fdsn"] == "error" and "internal" in res["fdsn_message"]


@pytest.mark.parametrize(("server", "base"), [
    ("earthscope", "https://service.earthscope.org"),
    ("AUSPASS", "http://auspass.edu.au"),
    ("GFZ", "https://geofon.gfz.de"),
    ("https://station.example.org", "https://station.example.org"),
    ("station.example.org:8002", "http://station.example.org:8002"),
])
def test_fdsn_probe_checks_the_resolved_host_before_connecting(monkeypatch, server, base):
    from routes import station_org_routes as stations

    check = Mock()
    probe = Mock()
    probe.return_value.get_stations.return_value = [[[Mock(code="BHZ")]]]
    monkeypatch.setattr(stations, "_public_host", check)
    monkeypatch.setattr(fdsn, "Client", probe)
    assert stations._test_fdsn(server, "PS", "JAY") == ["BHZ"]
    check.assert_called_once_with(urlparse(base).hostname)
    probe.assert_called_once_with(base, timeout=stations.CONNECT_TIMEOUT)
    probe.return_value.get_stations.assert_called_once_with(network="PS", station="JAY", level="channel")


def test_member_station_list_and_profile_follow_the_organization(client):
    """Audit UI #6/#4: the Stasiun and Trace pages list the organization's enabled stations."""
    org = make_org("Live")
    admin = member(client, org, "adm", "org_admin")
    viewer = member(client, org, "vw", "viewer")
    ids = [station(f"L{i}") for i in range(3)]
    for sid in ids[:2]:
        client.put(f"/api/v1/station/org/{sid}", json={"enabled": True}, headers=admin)
    listed = client.get("/api/v1/station/getall", headers=viewer).json()["data"]
    assert sorted(s["code"] for s in listed["stations"]) == ["L0", "L1"] and listed["total"] == 2
    me = client.get("/api/v1/user/me", headers=viewer).json()["data"]
    assert sorted(me["stations"]) == sorted(str(i) for i in ids[:2])
    client.put(f"/api/v1/station/org/{ids[0]}", json={"enabled": False}, headers=admin)
    assert [s["code"] for s in client.get("/api/v1/station/getall", headers=viewer).json()["data"]["stations"]] == ["L1"]
