"""Keycloak user management for AUTH_PROVIDER=oidc (PRD D11): the org admin pages call these
instead of writing passwords or roles locally. Uses the Admin REST API with a service-account
client (`KEYCLOAK_ADMIN_CLIENT_ID`/`_SECRET`, realm-management role `manage-users`)."""
import os

import requests

from auth.oidc import ROLES, config
from utils.errors import ApiError

TIMEOUT = 10


def _realm():
    internal = config()["internal"]
    base, realm = internal.split("/realms/", 1)
    return base, realm.strip("/")


def _session() -> requests.Session:
    base, realm = _realm()
    client_id, secret = os.getenv("KEYCLOAK_ADMIN_CLIENT_ID"), os.getenv("KEYCLOAK_ADMIN_CLIENT_SECRET")
    if not client_id or not secret:
        raise ApiError(503, "DIRECTORY_UNAVAILABLE", "Pengelolaan akun Keycloak belum dikonfigurasi")
    token = requests.post(
        f"{base}/realms/{realm}/protocol/openid-connect/token",
        data={"grant_type": "client_credentials", "client_id": client_id, "client_secret": secret},
        timeout=TIMEOUT,
    )
    token.raise_for_status()
    session = requests.Session()
    session.headers["Authorization"] = f"Bearer {token.json()['access_token']}"
    session.admin = f"{base}/admin/realms/{realm}"  # base URL for the calls below
    return session


def _call(session, method, path, **kwargs):
    response = session.request(method, session.admin + path, timeout=TIMEOUT, **kwargs)
    if response.status_code == 409:
        raise ApiError(409, "DUPLICATE", "Username atau email sudah ada di Keycloak")
    response.raise_for_status()
    return response


def _api_client_id(session) -> str:
    clients = _call(session, "GET", "/clients", params={"clientId": config()["audience"]}).json()
    if not clients:
        raise ApiError(503, "DIRECTORY_UNAVAILABLE", "Client API tidak ada di realm")
    return clients[0]["id"]


def _set_role(session, user_id, role):
    """Replace the user's Seisra client role (one role per user)."""
    client = _api_client_id(session)
    path = f"/users/{user_id}/role-mappings/clients/{client}"
    current = [r for r in _call(session, "GET", path).json() if r["name"] in ROLES]
    if current:
        _call(session, "DELETE", path, json=current)
    _call(session, "POST", path, json=[_call(session, "GET", f"/clients/{client}/roles/{role}").json()])


def _send_actions(session, user_id, actions):
    _call(session, "PUT", f"/users/{user_id}/execute-actions-email", json=actions)


def invite(org_slug: str, email: str, role: str) -> str:
    """Create the Keycloak user in the org group with the role, email them a set-password link,
    and return the Keycloak user id (= token `sub`)."""
    session = _session()
    created = _call(session, "POST", "/users", json={"username": email, "email": email, "enabled": True})
    user_id = created.headers["Location"].rstrip("/").rsplit("/", 1)[-1]
    group = _call(session, "GET", f"/group-by-path{config()['org_prefix']}{org_slug}").json()
    _call(session, "PUT", f"/users/{user_id}/groups/{group['id']}")
    _set_role(session, user_id, role)
    _send_actions(session, user_id, ["VERIFY_EMAIL", "UPDATE_PASSWORD"])
    return user_id


def set_role(idp_sub: str, role: str):
    _set_role(_session(), idp_sub, role)


def set_active(idp_sub: str, active: bool):
    _call(_session(), "PUT", f"/users/{idp_sub}", json={"enabled": active})


def reset_password(idp_sub: str):
    _send_actions(_session(), idp_sub, ["UPDATE_PASSWORD"])
