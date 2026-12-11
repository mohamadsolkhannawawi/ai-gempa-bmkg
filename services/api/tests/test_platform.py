"""Partner platform links (Synerra) and the weather lookup behind the event page."""


def test_platform_config_is_public_and_follows_synerra_url(client, monkeypatch):
    monkeypatch.delenv("SYNERRA_URL", raising=False)
    assert client.get("/api/v1/platform/config").json()["data"] == {"synerra_url": None}

    monkeypatch.setenv("SYNERRA_URL", " https://cuaca.example.org/ ")
    assert client.get("/api/v1/platform/config").json()["data"] == {"synerra_url": "https://cuaca.example.org"}
