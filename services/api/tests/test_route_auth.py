"""Every API route requires a logged-in user, except the ones listed in PUBLIC."""
from fastapi.routing import APIRoute

import controller_api

PUBLIC = {
    # No browser session. test_midtrans verifies provider signatures and independent status lookup.
    ("POST", "/api/v1/billing/webhook/midtrans"),
    ("POST", "/api/v1/user/login"),
    ("POST", "/api/v1/auth/signup"),
    ("POST", "/api/v1/auth/verify-email"),
    ("POST", "/api/v1/auth/accept-invite"),
    ("GET", "/api/v1/auth/config"),
    ("POST", "/api/v1/auth/sso/exchange"),
    ("GET", "/api/v1/platform/config"),
    ("GET", "/"),
}


def _dependency_names(dependant):
    for dep in dependant.dependencies:
        yield getattr(dep.call, "__name__", "")
        yield from _dependency_names(dep)


def test_every_route_requires_auth():
    open_routes = []
    for route in controller_api.app.routes:
        if not isinstance(route, APIRoute):
            continue
        for method in route.methods:
            if (method, route.path) in PUBLIC:
                continue
            if "get_current_user" not in set(_dependency_names(route.dependant)):
                open_routes.append(f"{method} {route.path}")
    assert open_routes == []


def test_open_endpoints_reject_anonymous(client):
    for method, path in [
        ("get", "/api/v1/pipeline/catalog"),
        ("get", "/api/v1/pipeline/profile"),
        ("post", "/api/v1/pipeline/apply"),
        ("post", "/api/v1/pipeline/compile"),
        ("get", "/api/v1/billing/summary"),
        ("get", "/api/v1/org/members"),
        ("get", "/api/v1/user/getall"),
        ("get", "/api/v1/pick/getbystation?station_id=x"),
    ]:
        assert getattr(client, method)(path).status_code == 401, path


def test_user_list_is_superadmin_only(client, user_token, admin_token):
    path = "/api/v1/user/getall"
    assert client.get(path, headers={"Authorization": f"Bearer {user_token}"}).status_code == 403
    res = client.get(path, headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 200
    assert all("password" not in u for u in res.json()["data"]["users"])
