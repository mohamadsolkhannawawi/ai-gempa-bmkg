"""Security controls: invoice race and segregation of duties, error detail, password policy,
login lockout, the audit log and token expiry."""
from datetime import datetime, timedelta, timezone

import pytest
from jose import jwt
from pymongo.errors import DuplicateKeyError

from conftest import db, login, make_org, make_user, member
from scripts.ensure_indexes import ensure_indexes
from services import billing_service
from services.user_service import check_password_policy
from utils import audit
from utils.errors import ApiError


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def topup_invoice(client, org):
    admin = member(client, org, f"adm{org['slug']}", "org_admin")
    quote = client.post("/api/v1/billing/quote", json={"topup_credits": 10_000}, headers=admin).json()["data"]
    return client.post("/api/v1/billing/checkout", json={"quote_id": quote["quote_id"]}, headers=admin).json()["data"]


# ------------------------------------------------------------------ invoices


def test_concurrent_paid_marks_grant_credits_once(client, admin_token):
    org = make_org()
    invoice = topup_invoice(client, org)
    stale = db.invoices.find_one({"number": invoice["number"]})  # both callers read it while still pending
    root = db.user.find_one({"username": "root"})
    billing_service._settle(db, stale, "paid", root["_id"])
    with pytest.raises(ValueError, match="INVOICE_NOT_PENDING"):
        billing_service._settle(db, stale, "paid", root["_id"])
    assert db.credit_ledger.count_documents({"org_id": org["_id"], "type": "topup"}) == 1
    res = client.post(f"/api/v1/billing/invoices/{invoice['_id']}/mark", json={"status": "paid"}, headers=bearer(admin_token))
    assert res.status_code == 409 and res.json()["code"] == "INVOICE_NOT_PENDING"


def test_invoice_numbers_are_sequential(client):
    org = make_org()
    first, second = topup_invoice(client, org), topup_invoice(client, make_org("B"))
    year = datetime.now(timezone.utc).year
    assert first["number"] == f"INV-{year}-000001" and second["number"] == f"INV-{year}-000002"


def test_concurrent_checkout_of_one_quote_is_duplicate(client, monkeypatch):
    ensure_indexes(db)
    org = make_org()
    quote = billing_service.create_quote(db, org["_id"], topup_credits=10_000)
    provider = billing_service.ManualProvider()
    provider.create_invoice(db, quote)
    with pytest.raises(DuplicateKeyError):  # unique quote_id index
        provider.create_invoice(db, quote)

    class Racing(billing_service.ManualProvider):
        def create_invoice(self, db, quote, actor_id=None):
            raise DuplicateKeyError("quote_id")

    db.invoices.delete_many({})
    monkeypatch.setattr(billing_service, "get_provider", lambda org_id, amount, selected: Racing())
    with pytest.raises(ValueError, match="DUPLICATE"):
        billing_service.checkout(db, org["_id"], quote["quote_id"], None)


def test_invoice_creator_cannot_mark_it(client, admin_token):
    org = make_org()
    root = db.user.find_one({"username": "root"})
    quote = billing_service.create_quote(db, org["_id"], topup_credits=10_000)
    invoice = billing_service.checkout(db, org["_id"], quote["quote_id"], root["_id"])
    assert invoice["created_by"] == root["_id"]
    res = client.post(f"/api/v1/billing/invoices/{invoice['_id']}/mark", json={"status": "paid"}, headers=bearer(admin_token))
    assert res.status_code == 403 and res.json()["code"] == "SELF_APPROVAL"
    assert db.invoices.find_one({"_id": invoice["_id"]})["status"] == "pending"


def test_only_org_admin_can_quote_and_checkout(client):
    org = make_org()
    make_user("root2", "root-pass-1", role="superadmin", org_id=org["_id"])
    headers = bearer(login(client, "root2", "root-pass-1"))
    assert client.post("/api/v1/billing/quote", json={"topup_credits": 10_000}, headers=headers).status_code == 403
    assert client.post("/api/v1/billing/checkout", json={"quote_id": "q_x"}, headers=headers).status_code == 403


# ------------------------------------------------------------------ error detail


def test_service_errors_hide_exception_text():
    from services.arrival_service import arrival_update_service
    from services.wadati_service import wadati_plot_service

    res = arrival_update_service(db, "not-an-object-id", "2026-01-01T00:00:00")
    assert res == {"status": False, "message": "update arrival failed", "data": None}
    res = wadati_plot_service(db, "not-an-object-id", {"role": "superadmin"})
    assert res["status"] is False and res["data"] is None and "ObjectId" not in res["message"]


# ------------------------------------------------------------------ password policy


@pytest.mark.parametrize("password,ok", [
    ("short1", False), ("onlyletters", False), ("12345678", False), ("xalice-pass1", False), ("good-pass-1", True),
])
def test_password_policy(password, ok):
    if ok:
        check_password_policy(password, "alice")
    else:
        with pytest.raises(ApiError) as err:
            check_password_policy(password, "alice")
        assert err.value.code == "VALIDATION_ERROR"


def change(client, headers, user_id, old, new):
    return client.put("/api/v1/user/updatepassword", json={"user_id": user_id, "old_password": old, "new_password": new},
                      headers=headers)


def test_password_change_enforces_policy_and_history(client):
    alice = make_user("alice", "first-pass-1")
    uid = str(alice["_id"])
    headers = bearer(login(client, "alice", "first-pass-1"))
    res = change(client, headers, uid, "first-pass-1", "no-digits-here")
    assert res.status_code == 400 and res.json()["code"] == "VALIDATION_ERROR"
    assert change(client, headers, uid, "first-pass-1", "first-pass-1").status_code == 400  # current password
    current = "first-pass-1"
    for new in ("second-pass-2", "third-pass-3", "fourth-pass-4"):
        assert change(client, headers, uid, current, new).json()["status"] is True
        current = new
    assert len(db.user.find_one({"_id": alice["_id"]})["password_history"]) == 3
    for old in ("first-pass-1", "second-pass-2", "third-pass-3"):
        assert change(client, headers, uid, current, old).status_code == 400
    assert change(client, headers, uid, current, "fifth-pass-5").json()["status"] is True
    assert change(client, headers, uid, "fifth-pass-5", "first-pass-1").json()["status"] is True  # fell out of history


def test_signup_uses_the_policy(client, monkeypatch):
    monkeypatch.setenv("ALLOW_SELF_SIGNUP", "true")
    body = {"org_name": "Lab", "username": "labadmin", "email": "lab@example.org", "password": "labadmin-1"}
    res = client.post("/api/v1/auth/signup", json=body)
    assert res.status_code == 400 and res.json()["code"] == "VALIDATION_ERROR"


# ------------------------------------------------------------------ login lockout


def attempt(client, username, password):
    return client.post("/api/v1/user/login", json={"username": username, "password": password})


@pytest.mark.parametrize("username", ["alice", "ghost"])
def test_login_warns_then_locks(client, username):
    make_user("alice", "secret-pass-1")
    answers = [attempt(client, username, "wrong-pass-1") for _ in range(5)]
    assert [a.status_code for a in answers] == [401, 401, 401, 401, 403]
    assert answers[1].json()["message"] == "Username atau password salah"
    assert "Sisa 2 percobaan" in answers[2].json()["message"] and "Sisa 1 percobaan" in answers[3].json()["message"]
    assert answers[4].json()["code"] == "ACCOUNT_LOCKED"
    locked = attempt(client, username, "secret-pass-1")
    assert locked.status_code == 403 and locked.json()["code"] == "ACCOUNT_LOCKED"


def test_lock_expires_and_success_resets_counter(client):
    alice = make_user("alice", "secret-pass-1")
    for _ in range(5):
        attempt(client, "alice", "wrong-pass-1")
    db.login_attempts.update_one({"_id": "alice"}, {"$set": {"locked_until": datetime.now(timezone.utc) - timedelta(seconds=1)}})
    attempt(client, "alice", "wrong-pass-1")
    assert attempt(client, "alice", "secret-pass-1").status_code == 200
    assert db.login_attempts.find_one({"_id": "alice"}) is None
    assert db.user.find_one({"_id": alice["_id"]})["last_login_at"] is not None


# ------------------------------------------------------------------ audit log


def test_audit_chain_and_org_scoping(client, admin_token):
    org_a, org_b = make_org("A"), make_org("B")
    admin_a = member(client, org_a, "adminA", "org_admin")
    member(client, org_b, "adminB", "org_admin")
    operator = member(client, org_a, "opA", "operator")
    attempt(client, "adminA", "wrong-pass-1")
    client.post("/api/v1/org/invites", json={"email_or_username": "x@example.org", "role": "viewer"}, headers=admin_a)

    entries = list(db.audit_log.find().sort("seq", 1))
    assert [e["seq"] for e in entries] == list(range(1, len(entries) + 1))
    assert audit.verify_chain(db) is None
    failure = db.audit_log.find_one({"action": "auth.login", "result": "failure"})
    assert failure["actor_username"] == "adminA" and "password" not in str(failure["detail"])

    own = client.get("/api/v1/admin/audit", headers=admin_a).json()["data"]
    assert own["items"] and {i["org_id"] for i in own["items"]} == {str(org_a["_id"])}
    assert own["next_before"] is None
    everything = client.get("/api/v1/admin/audit?limit=2", headers=bearer(admin_token)).json()["data"]
    assert len(everything["items"]) == 2 and everything["next_before"]
    assert everything["items"][0]["seq"] > everything["items"][1]["seq"]
    older = client.get("/api/v1/admin/audit", params={"before": everything["next_before"]}, headers=bearer(admin_token)).json()["data"]
    assert all(i["at"] < everything["next_before"] for i in older["items"])
    invites = client.get("/api/v1/admin/audit?action=org.invite_create", headers=bearer(admin_token)).json()["data"]["items"]
    assert [i["action"] for i in invites] == ["org.invite_create"]
    assert client.get("/api/v1/admin/audit", headers=operator).status_code == 403

    db.audit_log.update_one({"seq": 2}, {"$set": {"action": "tampered"}})
    assert audit.verify_chain(db) == 2


def test_audit_record_never_raises_and_takes_forwarded_ip():
    class Broken:
        def __getattr__(self, name):
            raise RuntimeError("db down")

    audit.record(Broken(), None, None, "x")  # logged, not raised

    class Req:
        headers = {"x-forwarded-for": "203.0.113.9, 10.0.0.1"}
        client = None

    audit.record(db, Req(), {"username": "u"}, "test.action", detail={"new_password": "p", "token": "t", "ok": 1})
    entry = db.audit_log.find_one({"action": "test.action"})
    assert entry["ip"] == "203.0.113.9" and entry["detail"] == {"ok": 1}


# ------------------------------------------------------------------ token expiry


def test_expired_local_token_is_rejected(client):
    alice = make_user()
    expired = jwt.encode({"sub": "alice", "user_id": str(alice["_id"]), "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
                         "test-secret", algorithm="HS256")
    assert client.get("/api/v1/user/me", headers=bearer(expired)).status_code == 401
