def test_auth_config_tells_the_login_page_whether_signup_is_open(client, monkeypatch):
    monkeypatch.delenv("ALLOW_SELF_SIGNUP", raising=False)
    assert client.get("/api/v1/auth/config").json()["data"] == {"provider": "local", "allow_signup": False}
    monkeypatch.setenv("ALLOW_SELF_SIGNUP", "true")
    assert client.get("/api/v1/auth/config").json()["data"]["allow_signup"] is True
