"""AUTH_PROVIDER=oidc (PRD D11): Keycloak RS256 tokens verified against a fake JWKS, users
mirrored just in time, local password endpoints switched off."""
import time

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from jose import jwk, jwt

import auth
from auth import oidc
from conftest import db, make_org, make_user
from module_websockets.access import station_keys

ISSUER = "https://sso.example.org/realms/seisra"
_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
PRIVATE = _key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
PUBLIC = _key.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)


@pytest.fixture(autouse=True)
def oidc_mode(monkeypatch):
    monkeypatch.setattr(auth, "AUTH_PROVIDER", "oidc")
    monkeypatch.setattr("routes.org_routes.AUTH_PROVIDER", "oidc")
    monkeypatch.setenv("OIDC_ISSUER", ISSUER)
    monkeypatch.delenv("OIDC_ROLE_MAP", raising=False)
    public = {**jwk.construct(PUBLIC, "RS256").to_dict(), "kid": "k1"}
    monkeypatch.setattr(oidc, "_jwks", {"keys": [public], "at": time.time()})
    oidc._synced.clear()


def token(role="operator", org="org-a", **override):
    now = int(time.time())
    claims = {
        "iss": ISSUER,
        "aud": "seisra-api",
        "sub": "kc-123",
        "preferred_username": "ana",
        "email": "ana@example.org",
        "email_verified": True,
        "iat": now,
        "exp": now + 300,
        "resource_access": {"seisra-api": {"roles": [role]}},
        "groups": [f"/orgs/{org}"],
        **override,
    }
    return jwt.encode(claims, PRIVATE, algorithm="RS256", headers={"kid": "k1"})


def me(client, bearer):
    return client.get("/api/v1/user/me", headers={"Authorization": f"Bearer {bearer}"})


def test_valid_token_mirrors_the_user(client):
    org = make_org("Org A")
    assert me(client, token()).status_code == 200
    user = db.user.find_one({"idp_sub": "kc-123"})
    assert user["role"] == "operator" and user["org_id"] == org["_id"] and user["username"] == "ana"


@pytest.mark.parametrize(
    "override",
    [{"aud": "other-api"}, {"iss": "https://evil.example.org/realms/seisra"}, {"exp": int(time.time()) - 120}],
)
def test_wrong_audience_issuer_or_expired_token_is_rejected(client, override):
    make_org("Org A")
    assert me(client, token(**override)).status_code == 401


def test_hs256_and_unsigned_tokens_are_rejected(client):
    make_org("Org A")
    claims = jwt.get_unverified_claims(token())
    forged = jwt.encode(claims, "test-secret", algorithm="HS256")
    head, body, _ = token().split(".")
    unsigned = f"eyJhbGciOiJub25lIiwidHlwIjoiSldUIn0.{body}."
    assert me(client, forged).status_code == 401
    assert me(client, unsigned).status_code == 401


def test_missing_role_or_organization_is_forbidden(client):
    make_org("Org A")
    no_role = me(client, token(role="something-else"))
    assert no_role.status_code == 403 and no_role.json()["code"] == "NO_ROLE"
    no_org = me(client, token(org="unknown"))
    assert no_org.status_code == 403 and no_org.json()["code"] == "NO_ORG"


def test_role_map_translates_keycloak_role_names(client, monkeypatch):
    make_org("Org A")
    monkeypatch.setenv("OIDC_ROLE_MAP", '{"seismo-admin": "org_admin"}')
    assert me(client, token(role="seismo-admin")).json()["data"]["role"] == "org_admin"


def test_user_deactivated_in_the_app_is_rejected(client):
    make_org("Org A")
    assert me(client, token()).status_code == 200
    db.user.update_one({"idp_sub": "kc-123"}, {"$set": {"is_active": False}})
    assert me(client, token()).status_code == 401


def test_existing_local_user_is_linked_by_username(client):
    org = make_org("Org A")
    local = make_user("ana", "ana-pass-1", role="viewer", org_id=org["_id"])
    assert me(client, token()).status_code == 200
    assert db.user.count_documents({"username": "ana"}) == 1
    assert db.user.find_one({"_id": local["_id"]})["idp_sub"] == "kc-123"


def test_local_password_endpoints_are_off_and_config_says_oidc(client):
    login = client.post("/api/v1/user/login", json={"username": "ana", "password": "x"})
    assert login.status_code == 404 and login.json()["code"] == "AUTH_PROVIDER_OIDC"
    assert client.post("/api/v1/auth/signup", json={}).json()["code"] == "AUTH_PROVIDER_OIDC"
    config = client.get("/api/v1/auth/config").json()["data"]
    assert config == {"provider": "oidc", "issuer": ISSUER, "client_id": "seisra-web", "scopes": "openid profile email"}


def test_auth_check_for_nginx(client):
    make_org("Org A")
    assert client.get("/api/v1/auth/check").status_code == 401
    assert client.get("/api/v1/auth/check", headers={"Authorization": f"Bearer {token()}"}).status_code == 204


def test_invite_creates_the_keycloak_account(client, monkeypatch):
    org = make_org("Org A")
    calls = []
    monkeypatch.setattr("services.user_directory.invite", lambda slug, email, role: calls.append((slug, email, role)) or "kc-new")
    headers = {"Authorization": f"Bearer {token(role='org_admin')}"}
    res = client.post("/api/v1/org/invites", json={"email_or_username": "Budi@Example.org", "role": "viewer"}, headers=headers)
    assert res.status_code == 200 and calls == [(org["slug"], "budi@example.org", "viewer")]
    assert db.user.find_one({"idp_sub": "kc-new"})["org_id"] == org["_id"]


def test_waveform_socket_sees_only_enabled_org_stations():
    org = make_org("Org A")
    on = db.station.insert_one({"network": "AU", "code": "COEN"}).inserted_id
    off = db.station.insert_one({"network": "AU", "code": "MTN"}).inserted_id
    db.org_stations.insert_many([{"org_id": org["_id"], "station_id": on, "enabled": True}, {"org_id": org["_id"], "station_id": off, "enabled": False}])
    assert station_keys({"role": "operator", "org_id": org["_id"]}) == {"AU.COEN"}
    assert station_keys({"role": "superadmin"}) is None
