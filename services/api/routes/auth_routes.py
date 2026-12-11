"""Auth discovery for the frontend and the nginx `auth_request` check (PRD D11)."""
import os

from fastapi import APIRouter, Body, Depends, Request, Response

import auth
from auth import oidc
from configuration.database import get_db
from services import sso_service
from utils.util import get_response

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.get("/config")
def auth_config():
    """Public: lets the SPA pick the login flow at runtime."""
    if auth.AUTH_PROVIDER != "oidc":
        signup = os.getenv("ALLOW_SELF_SIGNUP", "false").lower() == "true"
        data = {"provider": "local", "allow_signup": signup}
        if sso_service.enabled():  # SSO button next to the password form (PRD D14)
            data["sso"] = sso_service.public_config()
        return get_response(True, "ok", data)
    cfg = oidc.config()
    return get_response(
        True, "ok", {"provider": "oidc", "issuer": cfg["issuer"], "client_id": cfg["client_id"], "scopes": "openid profile email"}
    )


@router.get("/check", status_code=204)
def auth_check(user: dict = Depends(auth.get_current_user)):
    """nginx `auth_request` target for /record-api/: 204 when the bearer token is valid."""
    return Response(status_code=204, headers={"X-User-Role": user.get("role") or ""})


@router.post("/sso/exchange")
def sso_exchange(request: Request, body: dict = Body(...)):
    """Public: trade a Keycloak access token for the app's own token (PRD D14, `SSO_LOGIN=true`)."""
    return sso_service.exchange(get_db(), body.get("access_token"), request)
