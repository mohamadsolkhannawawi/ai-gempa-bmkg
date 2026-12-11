"""Shared authentication and authorization for every API route (ARCHITECTURE §4.7).

Authorization always reads the user from the database; the JWT payload is only a hint
for the UI, so a role change applies on the next request.

AUTH_PROVIDER=local (default) verifies the app's own HS256 tokens; AUTH_PROVIDER=oidc verifies
Keycloak RS256 tokens and mirrors the user (auth/oidc.py, PRD D11)."""
import os

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt

from configuration.database import get_db
from utils.errors import ApiError

SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "")
if not SECRET_KEY:
    raise RuntimeError("JWT_SECRET_KEY is not set (see .env.example)")
ALGORITHM = "HS256"
AUTH_PROVIDER = os.environ.get("AUTH_PROVIDER", "local")
if AUTH_PROVIDER not in ("local", "oidc"):
    raise RuntimeError("AUTH_PROVIDER must be local or oidc")

ROLES = ("superadmin", "org_admin", "operator", "viewer")
# Roles that may change data inside their organization (DESIGN §2.2)
WRITE_ROLES = ("superadmin", "org_admin", "operator")
ADMIN_ROLES = ("superadmin", "org_admin")

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/user/login")


def _unauthorized():
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        raise _unauthorized()


def user_from_token(token: str):
    """Resolve a token to the user document, or raise 401/403. Also used by the WebSocket servers."""
    if AUTH_PROVIDER == "oidc":
        from auth import oidc

        try:
            user = oidc.user_from_token(token)
        except oidc.TokenRejected as exc:
            if exc.code:
                raise ApiError(403, exc.code, "Akun Keycloak belum punya role atau organisasi Seisra")
            raise _unauthorized()
        if user.get("is_active") is False:
            raise _unauthorized()
        return user
    payload = decode_token(token)
    users = get_db()["user"]
    user = None
    if payload.get("user_id"):
        try:
            user = users.find_one({"_id": ObjectId(payload["user_id"])})
        except InvalidId:
            user = None
    if user is None and payload.get("sub"):  # tokens issued before F1.3 carry only the username
        user = users.find_one({"username": payload["sub"]})
    if user is None or user.get("is_active") is False:
        raise _unauthorized()
    return user


def local_auth_only():
    """Dependency for password, signup and invite endpoints: Keycloak owns them in oidc mode."""
    if AUTH_PROVIDER == "oidc":
        raise ApiError(404, "AUTH_PROVIDER_OIDC", "Akun dikelola lewat Keycloak")


# POST routes a viewer may call: they change nothing but the caller's own password, or only compute
VIEWER_POST_ALLOWED = {
    "/api/v1/user/updatepassword",
    "/api/v1/pipeline/compile",
    "/api/v1/pipeline/estimate",
}


async def get_current_user(request: Request, token: str = Depends(oauth2_scheme)):
    user = user_from_token(token)
    request.state.user = user  # read by utils.audit.AuditedRoute and the 403 audit in controller_api
    # viewer is read-only everywhere (DESIGN §2.2)
    if (
        user.get("role") == "viewer"
        and request.method not in ("GET", "HEAD", "OPTIONS")
        and request.url.path not in VIEWER_POST_ALLOWED
        and not request.url.path.startswith("/api/v1/billing/notifications/")
    ):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="FORBIDDEN")
    if user.get("role") != "superadmin" and user.get("org_id"):
        org = get_db()["organizations"].find_one({"_id": user["org_id"]}, {"status": 1})
        if org and org.get("status") == "frozen":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="ORG_FROZEN")
    return user


def require_role(*roles):
    """Dependency that lets only the given roles through (403 otherwise)."""

    async def role_guard(user: dict = Depends(get_current_user)):
        if user.get("role") not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="FORBIDDEN")
        return user

    return role_guard


def require_same_org(user: dict, org_id) -> None:
    """Raise 403 unless the user belongs to `org_id`. Superadmin may act on any organization."""
    if user.get("role") == "superadmin":
        return
    if org_id is None or str(user.get("org_id")) != str(org_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="FORBIDDEN")


def org_filter(user: dict, field: str = "org_id") -> dict:
    """Mongo filter that limits a query to the user's organization (empty for superadmin)."""
    if user.get("role") == "superadmin":
        return {}
    return {field: user.get("org_id")}
