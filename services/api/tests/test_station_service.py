from conftest import db, login, make_user


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def add_station(code, status="enabled"):
    return db.station.insert_one({"code": code, "name": code, "network": "IA", "status": status}).inserted_id


def test_admin_assigns_stations_to_user(client, admin_token):
    station_id = add_station("MNAI")
    bob = make_user("bob", "bob-pass", disable_stations=["keep-me"])
    res = client.put(
        "/api/v1/user/station",
        json={"user_id": str(bob["_id"]), "station_id": [str(station_id)]},
        headers=auth(admin_token),
    )
    assert res.json()["status"] is True
    saved = db.user.find_one({"_id": bob["_id"]})
    assert saved["stations"] == [station_id]
    assert saved["disable_stations"] == ["keep-me"]


def test_only_superadmin_assigns_stations(client, user_token):
    alice = db.user.find_one({"username": "alice"})
    res = client.put(
        "/api/v1/user/station",
        json={"user_id": str(alice["_id"]), "station_id": [str(add_station("MNAI"))]},
        headers=auth(user_token),
    )
    assert res.status_code == 403


def test_get_all_by_status_for_a_regular_user(client):
    enabled, disabled = add_station("ON"), add_station("OFF", status="disabled")
    make_user("bob", "bob-pass", stations=[enabled, disabled])
    res = client.get(
        "/api/v1/station/getallbystatus",
        params={"station_status": "enabled"},
        headers=auth(login(client, "bob", "bob-pass")),
    )
    assert [s["code"] for s in res.json()["data"]] == ["ON"]


def test_get_all_by_status_for_superadmin(client, admin_token):
    add_station("ON")
    add_station("OFF", status="disabled")
    res = client.get("/api/v1/station/getallbystatus", params={"station_status": "disabled"}, headers=auth(admin_token))
    assert [s["code"] for s in res.json()["data"]] == ["OFF"]
