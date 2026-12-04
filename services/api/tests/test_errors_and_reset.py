from conftest import db, login, make_user


def test_error_body_carries_the_real_status(client, user_token):
    unauth = client.get("/api/v1/user/me")
    assert unauth.status_code == 401 and unauth.json()["code"] == 401
    assert unauth.headers.get("www-authenticate") == "Bearer"

    forbidden = client.get("/api/v1/user/getall", headers={"Authorization": f"Bearer {user_token}"})
    assert forbidden.status_code == 403 and forbidden.json()["code"] == 403

    missing = client.get("/api/v1/does-not-exist")
    assert missing.status_code == 404 and missing.json()["code"] == 404


def test_reset_password_returns_a_random_temporary_password(client, admin_token):
    bob = make_user("bob", "old-pass")
    res = client.put(
        "/api/v1/user/resetpassword",
        json={"user_id": str(bob["_id"])},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    temporary = res.json()["data"]["temporary_password"]
    assert temporary and temporary != "sispro123#"
    assert login(client, "bob", temporary)
    assert db.user.find_one({"_id": bob["_id"]})["password"] != temporary
