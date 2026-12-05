"""F1: organizations, roles, invitations, signup and /user/me."""
from conftest import db, login, make_org, make_user, member


def test_token_carries_org_and_role(client):
    org = make_org()
    make_user("ana", "ana-pass-1", role="org_admin", org_id=org["_id"])
    res = client.post("/api/v1/user/login", json={"username": "ana", "password": "ana-pass-1"}).json()["data"]
    assert res["role"] == "org_admin"
    from jose import jwt

    claims = jwt.get_unverified_claims(res["access_token"])
    assert claims["org_id"] == str(org["_id"]) and claims["role"] == "org_admin"


def test_viewer_is_read_only(client):
    org = make_org()
    viewer = member(client, org, "vera", "viewer")
    assert client.get("/api/v1/user/me", headers=viewer).status_code == 200
    assert client.post("/api/v1/pipeline/compile", json={"stages": {}}, headers=viewer).status_code == 200
    assert client.put("/api/v1/pick/update", json={"pick_id": "x", "timestamp": "t"}, headers=viewer).status_code == 403


def test_org_admin_sees_only_their_members(client):
    org_a, org_b = make_org("A"), make_org("B")
    admin_a = member(client, org_a, "adminA", "org_admin")
    member(client, org_b, "bobB", "operator")
    names = [m["username"] for m in client.get("/api/v1/org/members", headers=admin_a).json()["data"]]
    assert names == ["adminA"]
    bob = db.user.find_one({"username": "bobB"})
    assert client.put(f"/api/v1/org/members/{bob['_id']}", json={"role": "viewer"}, headers=admin_a).status_code == 404


def test_operator_cannot_manage_members(client):
    org = make_org()
    operator = member(client, org, "opi", "operator")
    assert client.get("/api/v1/org/members", headers=operator).status_code == 403


def test_invite_accept_and_login(client):
    org = make_org()
    admin = member(client, org, "adm", "org_admin")
    link = client.post("/api/v1/org/invites", json={"email_or_username": "new@example.org", "role": "viewer"},
                       headers=admin).json()["data"]["link"]
    token = link.split("token=")[1]
    res = client.post("/api/v1/auth/accept-invite", json={"token": token, "username": "newbie", "password": "newbie-pass"})
    assert res.json()["status"] is True
    created = db.user.find_one({"username": "newbie"})
    assert created["org_id"] == org["_id"] and created["role"] == "viewer"
    again = client.post("/api/v1/auth/accept-invite", json={"token": token, "username": "other", "password": "other-pass"})
    assert again.status_code == 400 and again.json()["code"] == "INVITE_INVALID"


def test_reset_forces_password_change(client):
    org = make_org()
    admin = member(client, org, "adm", "org_admin")
    member(client, org, "opi", "operator")
    opi = db.user.find_one({"username": "opi"})
    temporary = client.post(f"/api/v1/org/members/{opi['_id']}/reset-password", headers=admin).json()["data"]["temporary_password"]
    data = client.post("/api/v1/user/login", json={"username": "opi", "password": temporary}).json()["data"]
    assert data["must_change_password"] is True
    headers = {"Authorization": f"Bearer {data['access_token']}"}
    client.put("/api/v1/user/updatepassword", json={"user_id": str(opi["_id"]), "old_password": temporary,
                                                     "new_password": "brand-new-pass"}, headers=headers)
    assert db.user.find_one({"_id": opi["_id"]})["must_change_password"] is False


def test_signup_is_off_by_default(client, monkeypatch):
    monkeypatch.delenv("ALLOW_SELF_SIGNUP", raising=False)
    body = {"org_name": "Lab", "username": "labadmin", "email": "lab@example.org", "password": "lab-pass-1"}
    assert client.post("/api/v1/auth/signup", json=body).status_code == 404


def test_signup_creates_free_org_after_email_verification(client, monkeypatch, capsys):
    monkeypatch.setenv("ALLOW_SELF_SIGNUP", "true")
    body = {"org_name": "Lab", "username": "labadmin", "email": "lab@example.org", "password": "lab-pass-1"}
    assert client.post("/api/v1/auth/signup", json=body).json()["status"] is True
    assert client.post("/api/v1/user/login", json={"username": "labadmin", "password": "lab-pass-1"}).json()["message"] == "EMAIL_NOT_VERIFIED"
    token = capsys.readouterr().out.split("verify-email?token=")[1].split()[0]
    assert client.post("/api/v1/auth/verify-email", json={"token": token}).json()["status"] is True
    headers = {"Authorization": f"Bearer {login(client, 'labadmin', 'lab-pass-1')}"}
    me = client.get("/api/v1/user/me", headers=headers).json()["data"]
    assert me["role"] == "org_admin" and me["plan"]["id"] == "free"
    assert me["pipeline"]["preset"] == "standard" and me["credits"]["monthly"] == 30000
    assert client.post("/api/v1/auth/signup", json={**body, "username": "second"}).json()["code"] == "DUPLICATE"


def test_me_keeps_user_fields_at_top_level(client):
    org = make_org()
    headers = member(client, org, "ana", "operator")
    me = client.get("/api/v1/user/me", headers=headers).json()["data"]
    assert me["username"] == "ana" and "password" not in me
    assert me["org"]["name"] == "Org A"
    assert set(me) >= {"plan", "credits", "pipeline"}


def test_frozen_org_is_locked_out(client, admin_token):
    org = make_org()
    headers = member(client, org, "ana", "operator")
    client.put(f"/api/v1/admin/orgs/{org['_id']}", json={"status": "frozen"}, headers={"Authorization": f"Bearer {admin_token}"})
    assert client.get("/api/v1/user/me", headers=headers).status_code == 403


def test_migration_moves_legacy_users_and_keeps_default_org_running():
    from services.org_service import migrate_users

    station = db.station.insert_one({"code": "OLD", "network": "IA"}).inserted_id
    make_user("legacy", "legacy-pass", role="user", stations=[station])
    assert migrate_users(db) == 1
    assert migrate_users(db) == 0  # idempotent
    legacy = db.user.find_one({"username": "legacy"})
    assert legacy["role"] == "operator" and legacy["legacy_role"] == "user"
    assert db.org_stations.find_one({"org_id": legacy["org_id"], "station_id": station})["enabled"] is True
    assert db.subscriptions.find_one({"org_id": legacy["org_id"]})["plan_id"] == "institusi"


def test_demo_seed_creates_orgs_and_accounts_once(client):
    import importlib.util
    from pathlib import Path

    spec = importlib.util.spec_from_file_location("seed_demo", Path(__file__).resolve().parents[1] / "scripts" / "seed_demo.py")
    seed_demo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(seed_demo)
    for code in ("AAA", "BBB", "CCC", "DDD", "EEE", "FFF"):
        db.station.insert_one({"code": code, "network": "IA", "seeded": True})
    off = db.station.find_one({"code": "FFF"})["_id"]
    default_org = seed_demo.ensure_default_org(db)
    db.org_stations.insert_one({"org_id": default_org["_id"], "station_id": off, "enabled": False})

    created = seed_demo.seed(db, "demo-pass-123")
    assert {"BMKG Demo", "Org Gratis", "demo_admin", "demo_operator", "demo_viewer", "gratis_admin"} <= set(created)
    assert seed_demo.seed(db, "demo-pass-123") == []  # idempotent
    demo = db.organizations.find_one({"name": "BMKG Demo"})
    assert db.subscriptions.find_one({"org_id": demo["_id"]})["plan_id"] == "pro"
    assert db.org_stations.count_documents({"org_id": demo["_id"], "enabled": True}) == 5
    # default organization follows every seeded station, but a station switched off stays off
    assert db.org_stations.count_documents({"org_id": default_org["_id"], "enabled": True}) == 5
    assert db.org_stations.find_one({"org_id": default_org["_id"], "station_id": off})["enabled"] is False
    assert db.pipeline_lanes.find_one({"org_ids": demo["_id"]}) is not None
    assert login(client, "demo_viewer", "demo-pass-123")
