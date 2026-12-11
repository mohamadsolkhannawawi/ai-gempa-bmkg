"""SSO next to password login (PRD D14): AUTH_PROVIDER=local, SSO_LOGIN=true. A Keycloak access
token is exchanged once for the app's own token; local accounts, roles and orgs stay in Seisra."""
import time

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from jose import jwk, jwt

import auth
from auth import oidc
from conftest import db, make_org, make_user

ISSUER = "https://sso.example.org/realms/multihazard"
_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
PRIVATE = _key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
PUBLIC = _key.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)


@pytest.fixture(autouse=True)
def sso_mode(monkeypatch):
    monkeypatch.setattr(auth, "AUTH_PROVIDER", "local")
    monkeypatch.setenv("SSO_LOGIN", "true")
    monkeypatch.setenv("OIDC_ISSUER", ISSUER)
    monkeypatch.delenv("OIDC_CLIENT_ID", raising=False)
    public = {**jwk.construct(PUBLIC, "RS256").to_dict(), "kid": "k1"}
    monkeypatch.setattr(oidc, "_jwks", {"keys": [public], "at": time.time()})


def kc_token(**override):
    now = int(time.time())
    claims = {
        "iss": ISSUER,
        "aud": ["seisra-api", "account"],
        "azp": "seisra-web",
        "sub": "kc-ana",
        "preferred_username": "ana",
        "email": "ana@example.org",
        "iat": now,
        "exp": now + 300,
        **override,
    }
    return jwt.encode(claims, PRIVATE, algorithm="RS256", headers={"kid": "k1"})


def exchange(client, token):
    return client.post("/api/v1/auth/sso/exchange", json={"access_token": token})


def last_login_audit():
    return db.audit_log.find_one({"action": "auth.login"}, sort=[("seq", -1)])


def test_config_offers_sso_next_to_the_password_form(client):
    data = client.get("/api/v1/auth/config").json()["data"]
    assert data["provider"] == "local"
    assert data["sso"] == {"issuer": ISSUER, "client_id": "seisra-web"}


def test_config_has_no_sso_when_it_is_off(client, monkeypatch):
    monkeypatch.setenv("SSO_LOGIN", "false")
    assert "sso" not in client.get("/api/v1/auth/config").json()["data"]
    response = exchange(client, kc_token())
    assert response.status_code == 404 and response.json()["code"] == "SSO_DISABLED"


def test_exchange_signs_in_the_local_account_with_the_same_username(client):
    org = make_org("Org A")
    local = make_user("Ana", "ana-pass-1", role="org_admin", org_id=org["_id"])
    response = exchange(client, kc_token())
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["username"] == "Ana" and data["role"] == "org_admin"  # role from Seisra, not Keycloak
    me = client.get("/api/v1/user/me", headers={"Authorization": f"Bearer {data['access_token']}"})
    assert me.status_code == 200 and me.json()["data"]["role"] == "org_admin"
    assert db.user.find_one({"_id": local["_id"]})["last_login_at"] is not None
    assert "idp_sub" not in db.user.find_one({"_id": local["_id"]})  # the account stays local
    entry = last_login_audit()
    assert entry["result"] == "success" and entry["detail"] == {"method": "sso"}


def test_exchange_falls_back_to_the_email(client):
    make_user("ana.local", "ana-pass-1", role="operator", email="ANA@example.org")
    response = exchange(client, kc_token(preferred_username="someone-else"))
    assert response.status_code == 200 and response.json()["data"]["username"] == "ana.local"


def test_exchange_without_local_account_is_refused_and_creates_nothing(client):
    users_before = db.user.count_documents({})
    response = exchange(client, kc_token())
    assert response.status_code == 403 and response.json()["code"] == "SSO_NO_ACCOUNT"
    assert db.user.count_documents({}) == users_before
    entry = last_login_audit()
    assert entry["result"] == "failure" and entry["detail"] == {"method": "sso", "reason": "no_account"}


def test_exchange_for_a_disabled_account_is_refused(client):
    make_user("ana", "ana-pass-1", role="operator", is_active=False)
    response = exchange(client, kc_token())
    assert response.status_code == 403 and response.json()["code"] == "ACCOUNT_DISABLED"
    assert last_login_audit()["detail"]["reason"] == "disabled"


@pytest.mark.parametrize(
    "override",
    [
        {"aud": "other-api"},
        {"iss": "https://evil.example.org/realms/multihazard"},
        {"exp": int(time.time()) - 120},
        {"azp": "synerra-web"},
    ],
)
def test_exchange_rejects_foreign_or_expired_tokens(client, override):
    make_user("ana", "ana-pass-1", role="operator")
    response = exchange(client, kc_token(**override))
    assert response.status_code == 401 and response.json()["code"] == "SSO_TOKEN_INVALID"
    assert last_login_audit()["detail"] == {"method": "sso", "reason": "invalid_token"}


def test_exchange_rejects_tokens_signed_with_the_app_secret(client):
    make_user("ana", "ana-pass-1", role="operator")
    forged = jwt.encode(jwt.get_unverified_claims(kc_token()), "test-secret", algorithm="HS256")
    assert exchange(client, forged).status_code == 401


def test_exchange_needs_a_token(client):
    response = client.post("/api/v1/auth/sso/exchange", json={})
    assert response.status_code == 400 and response.json()["code"] == "VALIDATION_ERROR"


def test_password_login_still_works_with_sso_on(client):
    make_user("ana", "ana-pass-1", role="operator")
    response = client.post("/api/v1/user/login", json={"username": "ana", "password": "ana-pass-1"})
    assert response.status_code == 200
    assert not last_login_audit()["detail"]  # password sign-ins carry no SSO marker
