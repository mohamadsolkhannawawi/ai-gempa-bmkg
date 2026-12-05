"""OIDC (Keycloak) access tokens: RS256 verification against the realm JWKS and a
just-in-time mirror of the user in Mongo (PRD D11, docs/keycloak-integration.md).

Keycloak owns identity, role and organization membership; the app keeps a `user` document
keyed by `idp_sub` so existing routes, org filters and audit fields keep working."""
import json
import os
import time
from datetime import datetime, timezone

import requests
from jose import JWTError, jwt
from pymongo import ReturnDocument

from configuration.database import get_db

ROLES = ("superadmin", "org_admin", "operator", "viewer")  # highest first
LEEWAY_SEC = 60
SYNC_TTL_SEC = 60
JWKS_MIN_REFRESH_SEC = 30

_jwks = {"keys": [], "at": 0.0}
_synced = {}  # sub -> (time, fingerprint): skip the Mongo upsert while claims are unchanged


class TokenRejected(Exception):
    """Token is invalid (401) or valid but not usable here (`code` set: 403)."""

    def __init__(self, reason: str, code: str = None):
        super().__init__(reason)
        self.code = code


def config() -> dict:
    issuer = os.getenv("OIDC_ISSUER", "").rstrip("/")
    audience = os.getenv("OIDC_AUDIENCE", "seisra-api")
    # Inside compose the API may reach Keycloak by another host name than the browser does
    internal = os.getenv("OIDC_INTERNAL_URL", "").rstrip("/") or issuer
    return {
        "issuer": issuer,
        "internal": internal,
        "audience": audience,
        "client_id": os.getenv("OIDC_CLIENT_ID", "seisra-web"),
        "role_claim": os.getenv("OIDC_ROLE_CLAIM", f"resource_access.{audience}.roles"),
        "role_map": json.loads(os.getenv("OIDC_ROLE_MAP") or "{}"),
        "org_claim": os.getenv("OIDC_ORG_CLAIM", "groups"),
        "org_prefix": os.getenv("OIDC_ORG_GROUP_PREFIX", "/orgs/"),
    }


def _signing_key(kid: str) -> dict:
    for _ in range(2):
        for key in _jwks["keys"]:
            if key.get("kid") == kid:
                return key
        if time.time() - _jwks["at"] < JWKS_MIN_REFRESH_SEC:
            break  # unknown kid right after a refresh: do not let bad tokens hammer Keycloak
        url = f"{config()['internal']}/protocol/openid-connect/certs"
        _jwks.update(keys=requests.get(url, timeout=5).json().get("keys", []), at=time.time())
    raise TokenRejected("unknown signing key")


def verify(token: str) -> dict:
    """Claims of a valid access token; raises TokenRejected otherwise."""
    cfg = config()
    if not cfg["issuer"]:
        raise RuntimeError("AUTH_PROVIDER=oidc needs OIDC_ISSUER (see .env.example)")
    try:
        header = jwt.get_unverified_header(token)
        if header.get("alg") != "RS256":  # rejects alg=none and HS* keys forged from the public key
            raise TokenRejected("unexpected alg")
        return jwt.decode(
            token,
            _signing_key(header.get("kid")),
            algorithms=["RS256"],
            audience=cfg["audience"],
            issuer=cfg["issuer"],
            options={"leeway": LEEWAY_SEC},
        )
    except JWTError as exc:
        raise TokenRejected(str(exc))


def _claim(claims: dict, path: str):
    value = claims
    for part in path.split("."):
        value = value.get(part) if isinstance(value, dict) else None
    return value


def principal(claims: dict) -> dict:
    """Map token claims to {sub, username, email, role, org_slug}."""
    cfg = config()
    granted = {cfg["role_map"].get(r, r) for r in _claim(claims, cfg["role_claim"]) or []}
    role = next((r for r in ROLES if r in granted), None)
    if role is None:
        raise TokenRejected("no Seisra role", "NO_ROLE")
    prefix = cfg["org_prefix"]
    slugs = [g[len(prefix):].split("/")[0] for g in _claim(claims, cfg["org_claim"]) or [] if g.startswith(prefix)]
    return {
        "sub": claims["sub"],
        "username": claims.get("preferred_username") or claims["sub"],
        "email": claims.get("email"),
        "email_verified": bool(claims.get("email_verified")),
        "role": role,
        "org_slug": slugs[0] if slugs else None,
    }


def sync_user(p: dict) -> dict:
    """Upsert the Mongo mirror of a Keycloak user and return it."""
    db = get_db()
    fingerprint = (p["username"], p["email"], p["role"], p["org_slug"])
    seen = _synced.get(p["sub"])
    if seen and seen[1] == fingerprint and time.time() - seen[0] < SYNC_TTL_SEC:
        user = db.user.find_one({"idp_sub": p["sub"]})
        if user is not None:
            return user
    org = db.organizations.find_one({"slug": p["org_slug"]}, {"_id": 1}) if p["org_slug"] else None
    if org is None and p["role"] != "superadmin":
        raise TokenRejected("no organization", "NO_ORG")
    fields = {
        "idp": "oidc",
        "idp_sub": p["sub"],
        "username": p["username"],
        "email": p["email"],
        "email_verified": p["email_verified"],
        "role": p["role"],
        "org_id": org["_id"] if org else None,
        "last_login_at": datetime.now(timezone.utc),
    }
    # Link a user created before the switch (same username, no idp yet); Keycloak is the authority here
    match = {"idp_sub": p["sub"]}
    if db.user.find_one(match, {"_id": 1}) is None:
        legacy = db.user.find_one({"username": p["username"], "idp_sub": {"$exists": False}}, {"_id": 1})
        if legacy is not None:
            match = {"_id": legacy["_id"]}
    user = db.user.find_one_and_update(
        match,
        {
            "$set": fields,
            "$setOnInsert": {"is_active": True, "region": "Indonesia", "modules": [], "stations": [], "disable_stations": []},
        },
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    _synced[p["sub"]] = (time.time(), fingerprint)
    return user


def user_from_token(token: str) -> dict:
    return sync_user(principal(verify(token)))
