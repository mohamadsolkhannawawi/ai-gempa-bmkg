from unittest import mock

from conftest import load_worker

pick_service = load_worker("p-pick/service/pick_service.py", "pick_service")


class DonePool:
    def apply_async(self, func, args):
        return mock.Mock(get=lambda timeout=None: 0)


def test_predict_reports_success_for_every_request(monkeypatch):
    monkeypatch.setattr(pick_service, "_init_clients", lambda: None)
    monkeypatch.setattr(pick_service, "pool", DonePool())
    client = pick_service.app.test_client()

    for _ in range(pick_service.MAX_WORKERS + 3):
        body = client.post("/predict", json={"network": "IA", "station": "MNAI"}).get_json()
        assert body["success"] is True, body
