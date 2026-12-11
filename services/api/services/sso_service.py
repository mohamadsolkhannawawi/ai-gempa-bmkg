"""Single sign-on next to password login (PRD D14, `AUTH_PROVIDER=local` + `SSO_LOGIN=true`).

Keycloak only proves who the user is. The browser signs in at Keycloak (Authorization Code +
PKCE), then hands the Keycloak access token over once; the API checks it with the same RS256
verifier as `AUTH_PROVIDER=oidc` and answers with the app's own token, exactly like
`POST /user/login`. Seisra keeps its own accounts, roles and organizations: the token's
`preferred_username` (or, failing that, its email) must name an existing local account.
Accounts are never created here."""
import os
import re

import requests

from auth import oidc
from services.user_service import issue_login
from utils import audit
from utils.errors import ApiError


def enabled() -> bool:
    """SSO next to password login: local provider, `SSO_LOGIN=true` and an issuer to trust."""
    from auth import AUTH_PROVIDER

    return (
        AUTH_PROVIDER == "local"
        and os.getenv("SSO_LOGIN", "false").lower() == "true"
        and bool(oidc.config()["issuer"])
    )


def public_config() -> dict:
    """What the login page needs to start the Keycloak sign-in."""
    cfg = oidc.config()
    return {"issuer": cfg["issuer"], "client_id": cfg["client_id"]}


def _one(db, field: str, value: str):
    """The only user whose `field` equals `value` (case-insensitive), else None."""
    pattern = re.compile(f"^{re.escape(value)}$", re.IGNORECASE)
    found = list(db.user.find({field: pattern}).limit(2))
    return found[0] if len(found) == 1 else None


def _fail(db, request, actor, status, code, message, reason):
    audit.record(db, request, actor, "auth.login", "user", (actor or {}).get("_id"), "failure",
                 {"method": "sso", "reason": reason})
    raise ApiError(status, code, message)


def exchange(db, access_token, request=None):
    if not enabled():
        raise ApiError(404, "SSO_DISABLED", "Login SSO tidak diaktifkan")
    if not isinstance(access_token, str) or not access_token:
        raise ApiError(400, "VALIDATION_ERROR", "access_token wajib diisi")
    try:
        claims = oidc.verify(access_token)
    except oidc.TokenRejected:
        _fail(db, request, None, 401, "SSO_TOKEN_INVALID", "Token SSO tidak sah atau kedaluwarsa. Coba masuk lagi.",
              "invalid_token")
    except requests.RequestException:
        raise ApiError(503, "SSO_UNAVAILABLE", "Server SSO tidak dapat dihubungi. Masuk dengan username dan password.")
    # A token issued to another application of the realm is not a sign-in to Seisra
    azp = claims.get("azp")
    if azp and azp != oidc.config()["client_id"]:
        _fail(db, request, None, 401, "SSO_TOKEN_INVALID", "Token SSO tidak sah atau kedaluwarsa. Coba masuk lagi.",
              "invalid_token")

    name = str(claims.get("preferred_username") or "").strip()
    email = str(claims.get("email") or "").strip()
    user = (_one(db, "username", name) if name else None) or (_one(db, "email", email) if email else None)
    if user is None:
        _fail(db, request, {"username": name or email or "unknown"}, 403, "SSO_NO_ACCOUNT",
              "Akun SSO Anda belum terdaftar di Seisra. Minta admin organisasi membuat akun dengan username yang sama.",
              "no_account")
    if user.get("is_active") is False:
        _fail(db, request, user, 403, "ACCOUNT_DISABLED", "Akun ini dinonaktifkan oleh admin organisasi", "disabled")
    if user.get("email_verified") is False:
        _fail(db, request, user, 403, "EMAIL_NOT_VERIFIED", "Email belum diverifikasi", "email_not_verified")
    # The password lockout counter is left alone: SSO does not guess passwords.
    return issue_login(db, request, user, detail={"method": "sso"})
