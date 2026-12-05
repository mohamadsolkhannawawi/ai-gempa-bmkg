from conftest import make_user


def test_login_returns_token(client):
    make_user()
    res = client.post("/api/v1/user/login", json={"username": "alice", "password": "secret-pass"})
    assert res.status_code == 200
    assert res.json()["data"]["access_token"]


def test_login_rejects_wrong_password(client):
    make_user()
    res = client.post("/api/v1/user/login", json={"username": "alice", "password": "nope"})
    assert res.status_code == 401 and res.json()["code"] == "INVALID_CREDENTIALS"


def test_login_rejects_unknown_user_and_disabled_account(client):
    make_user(is_active=False)
    unknown = client.post("/api/v1/user/login", json={"username": "ghost", "password": "secret-pass"})
    assert unknown.status_code == 401 and unknown.json()["code"] == "INVALID_CREDENTIALS"
    disabled = client.post("/api/v1/user/login", json={"username": "alice", "password": "secret-pass"})
    assert disabled.status_code == 403 and disabled.json()["code"] == "ACCOUNT_DISABLED"


def test_me_requires_token(client):
    assert client.get("/api/v1/user/me").status_code == 401


def test_me_with_token(client, user_token):
    res = client.get("/api/v1/user/me", headers={"Authorization": f"Bearer {user_token}"})
    assert res.status_code == 200
