"""Auth discovery for the frontend and the nginx `auth_request` check (PRD D11)."""
import os

from fastapi import APIRouter, Depends, Response

import auth
from auth import oidc
from utils.util import get_response

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.get("/config")
async def auth_config():
    """Public: lets the SPA pick the login flow at runtime."""
    if auth.AUTH_PROVIDER != "oidc":
        signup = os.getenv("ALLOW_SELF_SIGNUP", "false").lower() == "true"
        return get_response(True, "ok", {"provider": "local", "allow_signup": signup})
    cfg = oidc.config()
    return get_response(
        True, "ok", {"provider": "oidc", "issuer": cfg["issuer"], "client_id": cfg["client_id"], "scopes": "openid profile email"}
    )


@router.get("/check", status_code=204)
async def auth_check(user: dict = Depends(auth.get_current_user)):
    """nginx `auth_request` target for /record-api/: 204 when the bearer token is valid."""
    return Response(status_code=204, headers={"X-User-Role": user.get("role") or ""})
