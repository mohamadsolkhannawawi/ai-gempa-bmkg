"""Stream one Kafka topic to one WebSocket client until either side ends (ws-general)."""
import asyncio
import json
import logging
import os

from aiokafka import AIOKafkaConsumer

log = logging.getLogger(__name__)


async def _forward(consumer, websocket, visible):
    async for msg in consumer:
        try:
            message = json.loads(msg.value.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as e:
            log.error("skipping undecodable message: %s", e)
            continue
        if visible(message):
            await websocket.send_json(message)


async def _until_disconnect(websocket):
    # Clients send nothing we need; reading is how a closed socket is noticed while Kafka is quiet.
    while (await websocket.receive())["type"] != "websocket.disconnect":
        pass


async def stream_topic(websocket, topic, visible):
    await websocket.send_json({"status": "connected"})
    # No group_id on purpose: every client must see every message (broadcast), from the latest offset.
    # shortcut: one consumer per client; switch to one shared consumer per process if clients reach the hundreds
    consumer = AIOKafkaConsumer(topic, bootstrap_servers=f"{os.getenv('kafka_host')}:{os.getenv('kafka_port')}")
    await consumer.start()
    forward = asyncio.create_task(_forward(consumer, websocket, visible))
    watch = asyncio.create_task(_until_disconnect(websocket))
    try:
        await asyncio.wait({forward, watch}, return_when=asyncio.FIRST_COMPLETED)
    finally:
        forward.cancel()
        watch.cancel()
        results = await asyncio.gather(forward, watch, return_exceptions=True)
        await consumer.stop()
    if isinstance(results[0], Exception):
        log.warning("stream %s ended: %r", topic, results[0])
    if watch.cancelled():  # the stream ended while the client is still connected
        try:
            await websocket.close()
        except Exception:
            pass  # already gone


def topic_sender(env_name, default):
    """Sender for controller_web_socket._serve; the topic name comes from .env like the AI workers'."""

    async def send(websocket, visible=lambda message: True):
        await stream_topic(websocket, os.getenv(env_name, default), visible)

    return send
