from conftest import db, make_org, member


def test_station_edit_is_audited_with_old_and_new_values(client):
    org = make_org()
    admin = member(client, org, "adm", "org_admin")
    content = "code,name,network,channel,longitude,latitude,elevation\nNEW1,Satu,IA,BHZ,110,-7,10\n"
    preview = client.post("/api/v1/station/import/preview", json={"format": "csv", "content": content}, headers=admin).json()["data"]
    client.post("/api/v1/station/import/commit", json={"preview_id": preview["preview_id"]}, headers=admin)
    sid = str(db.station.find_one({"code": "NEW1"})["_id"])

    res = client.put(f"/api/v1/station/{sid}", json={"name": "Satu Baru"}, headers=admin)
    assert res.json()["status"] is True
    entry = db.audit_log.find_one({"action": "station.update"})
    assert entry["detail"]["changed"]["name"] == {"from": "Satu", "to": "Satu Baru"}
    assert entry["org_id"] == org["_id"]


def test_member_and_plan_changes_keep_old_values(client, admin_token):
    org = make_org()
    admin = member(client, org, "adm", "org_admin")
    member(client, org, "opi", "operator")
    opi = db.user.find_one({"username": "opi"})
    client.put(f"/api/v1/org/members/{opi['_id']}", json={"role": "viewer"}, headers=admin)
    entry = db.audit_log.find_one({"action": "org.member_update"})
    assert entry["detail"]["changed"]["role"] == {"from": "operator", "to": "viewer"}

    root = {"Authorization": f"Bearer {admin_token}"}
    client.put(f"/api/v1/admin/orgs/{org['_id']}", json={"plan_id": "pro"}, headers=root)
    entry = db.audit_log.find_one({"action": "admin.org_update"})
    assert entry["detail"]["changed"]["plan_id"] == {"from": "free", "to": "pro"}


def test_settings_invite_revoke_and_pipeline_revert_are_audited(client):
    org = make_org()
    admin = member(client, org, "adm", "org_admin")
    client.put("/api/v1/org/settings", json={"name": "Nama Baru"}, headers=admin)
    entry = db.audit_log.find_one({"action": "org.settings_update"})
    assert entry["detail"]["changed"]["name"] == {"from": org["name"], "to": "Nama Baru"}

    client.post("/api/v1/org/invites", json={"email_or_username": "x@example.org", "role": "viewer"}, headers=admin)
    invite = db.invites.find_one({"org_id": org["_id"]})
    assert client.delete(f"/api/v1/org/invites/{invite['_id']}", headers=admin).json()["status"] is True
    assert db.audit_log.find_one({"action": "org.invite_revoke", "object_id": str(invite["_id"])})

    assert client.post("/api/v1/pipeline/revert-default", headers=admin).json()["status"] is True
    assert db.audit_log.find_one({"action": "pipeline.revert_default", "org_id": org["_id"]})


def test_older_write_endpoints_are_audited_without_body(client):
    org = make_org()
    operator = member(client, org, "opi", "operator")
    client.put("/api/v1/pick/update", json={"pick_id": "x", "timestamp": "t"}, headers=operator)
    entry = db.audit_log.find_one({"action": "data.write"})
    assert entry["actor_username"] == "opi"
    assert entry["detail"] == {"method": "PUT", "path": "/api/v1/pick/update"}
    client.post("/api/v1/user/login", json={"username": "opi", "password": "member-pass"})
    assert db.audit_log.count_documents({"action": "data.write"}) == 1  # login audits itself


def test_model_card_and_alert_changes_are_audited(client, admin_token):
    headers = {"Authorization": f"Bearer {admin_token}"}
    card = {"stage": "p_pick", "tier": "high", "model_id": "cnn-x", "version": "1", "metrics": {"f1": 0.9}, "status": "preview"}
    assert client.post("/api/v1/admin/models", json=card, headers=headers).json()["status"] is True
    alert_id = db.alerts.insert_one({"kind": "ledger", "resolved": False}).inserted_id
    assert client.put(f"/api/v1/admin/alerts/{alert_id}", headers=headers).json()["status"] is True
    actions = {e["action"] for e in db.audit_log.find()}
    assert {"admin.model_register", "admin.alert_resolve"} <= actions
