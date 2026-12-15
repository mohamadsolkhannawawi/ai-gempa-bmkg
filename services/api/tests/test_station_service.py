from conftest import db, login, make_user


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def add_station(code, status="enabled"):
    return db.station.insert_one({"code": code, "name": code, "network": "IA", "status": status}).inserted_id


def test_trace_toggle_preserves_profile_and_other_stations(client):
    first, second = add_station("MNAI"), add_station("BJI")
    bob = make_user("bob", "bob-pass", role="operator", stations=[first, second], modules=["picking"])
    headers = auth(login(client, "bob", "bob-pass"))

    def toggle(station, status):
        return client.put(
            "/api/v1/station/updatestatus",
            json={"station_id": str(station), "status": status},
            headers=headers,
        ).json()["status"]

    assert toggle(first, "disable") and toggle(first, "disable")
    assert toggle(second, "disable")
    assert db.user.find_one({"_id": bob["_id"]})["disable_stations"] == [first, second]
    assert toggle(first, "enable") and toggle(first, "enable")
    assert not toggle(first, "invalid")
    saved = db.user.find_one({"_id": bob["_id"]})
    assert saved["disable_stations"] == [second]
    assert saved["modules"] == bob["modules"]
    assert saved["stations"] == bob["stations"]


def test_viewer_cannot_toggle_trace(client):
    station = add_station("MNAI")
    viewer = make_user(role="viewer", stations=[station])
    res = client.put(
        "/api/v1/station/updatestatus",
        json={"station_id": str(station), "status": "disable"},
        headers=auth(login(client)),
    )
    assert res.status_code == 403
    assert db.user.find_one({"_id": viewer["_id"]})["disable_stations"] == []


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
