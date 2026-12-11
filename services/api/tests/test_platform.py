"""Partner platform links (Synerra) and the weather lookup behind the event page."""


def test_platform_config_is_public_and_follows_synerra_url(client, monkeypatch):
    monkeypatch.delenv("SYNERRA_URL", raising=False)
    assert client.get("/api/v1/platform/config").json()["data"] == {"synerra_url": None}

    monkeypatch.setenv("SYNERRA_URL", " https://cuaca.example.org/ ")
    assert client.get("/api/v1/platform/config").json()["data"] == {"synerra_url": "https://cuaca.example.org"}


class FakeResponse:
    def __init__(self, payload, status=200):
        self.payload, self.status_code = payload, status

    def raise_for_status(self):
        if self.status_code >= 400:
            import requests

            raise requests.HTTPError(f"{self.status_code}")

    def json(self):
        return self.payload


NEAR = {
    "query": {"lat": 1.4, "lon": 124.9},
    "station": {"id": "manado", "name": "Manado", "distance_km": 12.3, "observation": {"temperature": 27.1},
                "forecast_status": "available", "forecast": []},
    "nowcast": None,
    "url": "https://cuaca.example.org/?station=manado",
    "extra": "dropped",
}


def test_weather_near_needs_login(client):
    assert client.get("/api/v1/weather/near?lat=1&lon=2").status_code == 401


def test_weather_near_proxies_synerra(client, user_token, monkeypatch):
    import services.synerra_service as synerra

    calls = []

    def fake_get(url, params, timeout):
        calls.append((url, params, timeout))
        return FakeResponse(dict(NEAR))

    monkeypatch.setenv("SYNERRA_URL", "https://cuaca.example.org/")
    monkeypatch.setattr(synerra.requests, "get", fake_get)
    res = client.get("/api/v1/weather/near?lat=1.4&lon=124.9", headers={"Authorization": f"Bearer {user_token}"})

    assert res.status_code == 200
    data = res.json()["data"]
    assert calls == [("https://cuaca.example.org/api/weather/near", {"lat": 1.4, "lon": 124.9}, 5)]
    assert data["station"]["name"] == "Manado" and data["nowcast"] is None
    assert data["url"] == "https://cuaca.example.org/?station=manado"
    assert "extra" not in data


def test_weather_near_only_links_into_synerra(client, user_token, monkeypatch):
    import services.synerra_service as synerra

    monkeypatch.setenv("SYNERRA_URL", "https://cuaca.example.org")
    monkeypatch.setattr(synerra.requests, "get", lambda *a, **k: FakeResponse({**NEAR, "url": "javascript:alert(1)"}))
    data = client.get("/api/v1/weather/near?lat=1&lon=2", headers={"Authorization": f"Bearer {user_token}"}).json()["data"]
    assert data["url"] == "https://cuaca.example.org/"


def test_weather_near_rejects_bad_coordinates(client, user_token, monkeypatch):
    monkeypatch.setenv("SYNERRA_URL", "https://cuaca.example.org")
    headers = {"Authorization": f"Bearer {user_token}"}
    for query in ("", "?lat=1", "?lat=abc&lon=2", "?lat=91&lon=2", "?lat=1&lon=-181", "?lat=nan&lon=2"):
        res = client.get(f"/api/v1/weather/near{query}", headers=headers)
        assert res.status_code == 400, query
        assert res.json()["code"] == "VALIDATION_ERROR"


def test_weather_near_reports_synerra_unavailable(client, user_token, monkeypatch):
    import requests

    import services.synerra_service as synerra

    headers = {"Authorization": f"Bearer {user_token}"}
    monkeypatch.delenv("SYNERRA_URL", raising=False)
    res = client.get("/api/v1/weather/near?lat=1&lon=2", headers=headers)
    assert res.status_code == 503 and res.json()["code"] == "SYNERRA_UNAVAILABLE"

    monkeypatch.setenv("SYNERRA_URL", "https://cuaca.example.org")

    def down(*args, **kwargs):
        raise requests.ConnectionError("down")

    for fake in (down, lambda *a, **k: FakeResponse({}, 502), lambda *a, **k: FakeResponse(["not", "a", "dict"])):
        monkeypatch.setattr(synerra.requests, "get", fake)
        res = client.get("/api/v1/weather/near?lat=1&lon=2", headers=headers)
        assert res.status_code == 503 and res.json()["code"] == "SYNERRA_UNAVAILABLE"
