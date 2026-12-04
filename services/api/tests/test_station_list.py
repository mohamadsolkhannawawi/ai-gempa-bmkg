from conftest import db, login, make_user


def add_station(code, name):
    return db.station.insert_one(
        {"code": code, "name": name, "network": "IA", "channel": ["BHZ"], "latitude": 0, "longitude": 0}
    ).inserted_id


def get(client, token, **params):
    res = client.get("/api/v1/station/getall", params=params, headers={"Authorization": f"Bearer {token}"})
    return res.json()["data"]


def test_search_matches_code_or_name_and_paginates(client, admin_token):
    for i in range(12):
        add_station(f"ST{i:02d}", f"Stasiun {i}")
    add_station("JAGI", "Jajag")

    assert [s["code"] for s in get(client, admin_token, q="jagi")["stations"]] == ["JAGI"]
    assert [s["code"] for s in get(client, admin_token, q="jajag")["stations"]] == ["JAGI"]

    page2 = get(client, admin_token, page=2, limit=10)
    assert page2["total"] == 13
    assert len(page2["stations"]) == 3


def test_total_counts_only_the_users_stations(client):
    mine = add_station("MINE", "Milik saya")
    add_station("OTHR", "Milik orang lain")
    make_user("bob", "bob-pass", stations=[mine])
    data = get(client, login(client, "bob", "bob-pass"), page=1, limit=10)
    assert data["total"] == 1
    assert [s["code"] for s in data["stations"]] == ["MINE"]
