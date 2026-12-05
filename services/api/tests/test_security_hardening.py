from fastapi.testclient import TestClient

import controller_api
import routes.user_routes
import services.user_service
from conftest import make_user


def test_cross_origin_requests_get_no_cors_grant(client, user_token):
    res = client.get(
        "/api/v1/user/me",
        headers={"Origin": "https://evil.example", "Authorization": f"Bearer {user_token}"},
    )
    assert "access-control-allow-origin" not in res.headers
    preflight = client.options(
        "/api/v1/user/me",
        headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "GET"},
    )
    assert "access-control-allow-origin" not in preflight.headers


def test_unhandled_error_hides_internal_detail(user_token, monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("mongodb://secret-host:27017 exploded")

    monkeypatch.setattr(routes.user_routes, "user_get_detail_me_service", boom)
    client = TestClient(controller_api.app, raise_server_exceptions=False)
    res = client.get("/api/v1/user/me", headers={"Authorization": f"Bearer {user_token}"})
    assert res.status_code == 500
    assert res.json()["code"] == "INTERNAL_ERROR"
    assert "secret-host" not in res.text


def test_reset_password_failure_hides_internal_detail(client, admin_token, monkeypatch):
    bob = make_user("bob", "old-pass")

    def boom(*args, **kwargs):
        raise RuntimeError("secret-host down")

    monkeypatch.setattr(services.user_service, "set_temporary_password", boom)
    res = client.put(
        "/api/v1/user/resetpassword",
        json={"user_id": str(bob["_id"])},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert "secret-host" not in res.text
    assert res.json()["message"] == "reset password failed"
