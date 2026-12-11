"""Refused requests (403) are written to audit_log, and superadmin can check the hash chain."""
from conftest import db, make_org, member


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def test_viewer_write_refusal_is_audited_with_actor_and_endpoint(client):
    org = make_org()
    viewer = member(client, org, "vio", "viewer")
    res = client.put("/api/v1/org/settings", json={"name": "X"}, headers=viewer)
    assert res.status_code == 403
    entry = db.audit_log.find_one({"action": "access.denied"})
    assert entry["actor_username"] == "vio"
    assert entry["org_id"] == org["_id"]
    assert entry["object_type"] == "endpoint"
    assert entry["object_id"] == "PUT /api/v1/org/settings"
    assert entry["result"] == "failure"


def test_role_refusal_is_audited_and_listed_for_the_org_admin(client):
    org = make_org()
    admin = member(client, org, "adm", "org_admin")
    operator = member(client, org, "opi", "operator")
    assert client.get("/api/v1/admin/audit", headers=operator).status_code == 403
    items = client.get("/api/v1/admin/audit?action=access.denied", headers=admin).json()["data"]["items"]
    assert [(i["actor_username"], i["object_id"]) for i in items] == [("opi", "GET /api/v1/admin/audit")]


def test_login_refusal_is_not_audited_twice(client):
    org = make_org()
    member(client, org, "gone", "operator")
    db.user.update_one({"username": "gone"}, {"$set": {"is_active": False}})
    client.post("/api/v1/user/login", json={"username": "gone", "password": "member-pass"})
    assert db.audit_log.count_documents({"action": "access.denied"}) == 0


def test_superadmin_can_verify_the_audit_chain(client, admin_token):
    org = make_org()
    admin = member(client, org, "adm", "org_admin")
    member(client, org, "opi", "operator")
    root = bearer(admin_token)
    ok = client.get("/api/v1/admin/audit/verify", headers=root).json()["data"]
    assert ok["intact"] is True and ok["broken_seq"] is None
    assert ok["entries"] == db.audit_log.count_documents({}) > 0

    assert client.get("/api/v1/admin/audit/verify", headers=admin).status_code == 403
    db.audit_log.update_one({"seq": 1}, {"$set": {"action": "tampered"}})
    broken = client.get("/api/v1/admin/audit/verify", headers=root).json()["data"]
    assert broken["intact"] is False and broken["broken_seq"] == 1
