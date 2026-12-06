"""F1.9: WebSocket token check and per-organization filtering."""
import asyncio

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

import controller_web_socket
from conftest import login, make_org, make_user
from module_websockets.access import visible_to


async def fake_sender(websocket, visible):
    await websocket.send_json({"status": "connected"})
    for message in (
        {"pipeline_ctx": {"source": "live", "org_ids": ["other-org"]}, "id": "hidden"},
        {"pipeline_ctx": {"source": "sandbox", "org_ids": []}, "id": "sandbox"},
        {"id": "legacy"},
    ):
        if visible(message):
            await websocket.send_json(message)
    await websocket.close()


def test_socket_without_token_is_closed_with_4401(monkeypatch):
    monkeypatch.setattr(controller_web_socket, "picking_send_messages", fake_sender)
    with TestClient(controller_web_socket.app).websocket_connect("/wspicking") as ws:
        with pytest.raises(WebSocketDisconnect) as closed:
            ws.receive_json()
    assert closed.value.code == 4401


def test_socket_streams_only_visible_messages(client, monkeypatch):
    monkeypatch.setattr(controller_web_socket, "picking_send_messages", fake_sender)
    org = make_org()
    make_user("ana", "ana-pass-1", role="operator", org_id=org["_id"])
    token = login(client, "ana", "ana-pass-1")
    with TestClient(controller_web_socket.app).websocket_connect(f"/wspicking?token={token}") as ws:
        assert ws.receive_json() == {"status": "connected"}
        assert ws.receive_json()["id"] == "legacy"


def test_kafka_consumer_stops_when_client_disconnects(monkeypatch):
    """A quiet topic must not keep the consumer alive after the client leaves (uvicorn does not cancel the handler)."""
    from module_websockets import kafka_stream

    consumers = []

    class FakeConsumer:
        def __init__(self, topic, **kwargs):
            self.topic, self.stopped = topic, False
            consumers.append(self)

        async def start(self):
            pass

        async def stop(self):
            self.stopped = True

        def __aiter__(self):
            return self

        async def __anext__(self):
            await asyncio.sleep(3600)  # no traffic

    class FakeSocket:
        def __init__(self):
            self.sent = []

        async def send_json(self, message):
            self.sent.append(message)

        async def receive(self):
            return {"type": "websocket.disconnect", "code": 1001}

        async def close(self):
            raise AssertionError("must not close a socket the client already closed")

    monkeypatch.setattr(kafka_stream, "AIOKafkaConsumer", FakeConsumer)
    monkeypatch.setenv("event_topic", "event-from-env")
    socket = FakeSocket()
    asyncio.run(asyncio.wait_for(controller_web_socket.event_send_messages(socket), timeout=5))
    assert socket.sent == [{"status": "connected"}]
    assert consumers[0].topic == "event-from-env" and consumers[0].stopped


def test_visibility_rules():
    user = {"role": "operator", "org_id": "org-a"}
    visible = visible_to(user)
    assert visible({"pipeline_ctx": {"source": "live", "org_ids": ["org-a", "org-b"]}})
    assert visible([{"pipeline_ctx": {"source": "live", "org_ids": ["org-a"]}}])
    assert not visible({"pipeline_ctx": {"source": "live", "org_ids": ["org-b"]}})
    assert visible_to({"role": "superadmin"})({"pipeline_ctx": {"source": "live", "org_ids": ["org-b"]}})
