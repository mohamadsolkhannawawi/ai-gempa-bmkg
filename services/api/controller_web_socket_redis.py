"""Authenticated Trace history and live SeedLink packets via Socket.IO."""
import asyncio
import json
import logging
import math
import os
import re
import time
from datetime import datetime, timezone

from dotenv import load_dotenv
from fastapi import FastAPI
from redis import asyncio as redis
from socketio import ASGIApp, AsyncServer
from socketio.exceptions import ConnectionRefusedError

from module_websockets.access import station_keys

load_dotenv()
logger = logging.getLogger("uvicorn.error")
redis_client = redis.Redis(
    host=os.getenv("redis_host", "localhost"),
    port=int(os.getenv("redis_port", 6379)),
    decode_responses=True,
    socket_connect_timeout=5,
)

sio = AsyncServer(async_mode="asgi", cors_allowed_origins="*")
app = FastAPI()
app.mount("/", ASGIApp(sio, socketio_path="socket.io"))

CHANNEL = re.compile(r"[\w-]+\.[\w-]+\.[\w-]*\.[\w-]+", re.ASCII)
HISTORY_SECONDS = 1800
ACCESS_REFRESH_SECONDS = 10


def _packet(raw: str, now: float):
    """Use sample time as well as cache expiry. Never interpolate across invalid packets."""
    try:
        packet = json.loads(raw)
        if not float(packet["expiration_timestamp"]) > now or not isinstance(packet["starttime"], str):
            return None
        end = datetime.fromisoformat(packet["endtime"].replace("Z", "+00:00"))
        if end.tzinfo is None:
            end = end.replace(tzinfo=timezone.utc)
        if not now - HISTORY_SECONDS <= end.timestamp() <= now + 5:
            return None
        if not packet["waveform"] or not all(math.isfinite(x) for x in packet["waveform"]):
            return None
        return packet
    except (TypeError, KeyError, ValueError, AttributeError, OverflowError):
        return None


async def fetch_valid_data(channel: str) -> list:
    messages = await redis_client.lrange(f"{channel}_history", -6000, -1)
    now = time.time()
    packets = [p for raw in messages if (p := _packet(raw, now))]
    return sorted(packets, key=lambda p: p["starttime"])


class ChannelFeed:
    """Share one Redis reader per channel in this worker, even across multiple tabs."""

    def __init__(self, channel, sid):
        self.channel = channel
        self.members = {sid}
        self.task = asyncio.create_task(self.listen())

    async def send(self, event, packets):
        for sid in tuple(self.members):
            if sid in self.members:
                await sio.emit(f"{event}-{self.channel}", packets, to=sid)

    async def listen(self):
        while self.members:
            try:
                async with redis_client.pubsub() as stream:
                    await stream.subscribe(self.channel)
                    async for msg in stream.listen():
                        if msg["type"] == "subscribe":
                            # Subscribe before reading history. Packets arriving during the read
                            # queue up here and the UI de-duplicates the overlap by sample time.
                            await self.send("data", await fetch_valid_data(self.channel))
                        elif msg["type"] == "message":
                            packet = _packet(msg["data"], time.time())
                            if packet:
                                await self.send("delta", [packet])
            except Exception:
                logger.warning("Waveform reader interrupted for %s, retrying", self.channel, exc_info=True)
            await asyncio.sleep(2)


feeds: dict[str, ChannelFeed] = {}


class WaveformSession:
    """Recheck one tab's subscriptions together, independent of the packet rate."""

    def __init__(self, sid, user):
        self.sid = sid
        self.identity = {"role": user.get("role"), "org_id": user.get("org_id")}
        self.channels = set()
        self.pending = set()
        self.changed = asyncio.Event()
        self.task = asyncio.create_task(self.monitor())

    async def monitor(self):
        while sessions.get(self.sid) is self:
            if self.channels:
                try:
                    await asyncio.wait_for(self.changed.wait(), ACCESS_REFRESH_SECONDS)
                except asyncio.TimeoutError:
                    pass
            else:
                await self.changed.wait()
            self.changed.clear()
            pending, self.pending = self.pending, set()
            channels = tuple(self.channels)
            try:
                stations = await asyncio.wait_for(asyncio.to_thread(station_keys, self.identity), timeout=5)
            except Exception:
                # Stop delivery when permissions cannot be checked. Retry the subscriptions
                # with a fresh history once MongoDB is available again.
                logger.warning("Waveform station lookup failed, pausing subscriptions")
                self.pending.update(self.channels)
                for channel in tuple(self.channels):
                    await _leave(self.sid, channel)
                continue
            for channel in channels:
                if stations is not None and channel.rsplit(".", 2)[0] not in stations:
                    pending.discard(channel)
                    await unwatch_waveform(self.sid, channel)
            await asyncio.gather(*(self.join(channel) for channel in pending))

    async def join(self, channel):
        if channel not in self.channels:
            return
        feed = feeds.get(channel)
        if feed is None:
            feeds[channel] = ChannelFeed(channel, self.sid)
            return
        # A joining (or legacy polling) tab gets its own history, never the other tabs.
        feed.members.add(self.sid)
        try:
            packets = await asyncio.wait_for(fetch_valid_data(channel), timeout=5)
            if self.sid in feed.members:
                await sio.emit(f"data-{channel}", packets, to=self.sid)
        except Exception:
            logger.warning("Waveform history interrupted for %s, retrying", channel)
            if self.sid in feed.members:
                self.pending.add(channel)


sessions: dict[str, WaveformSession] = {}


@sio.event
async def connect(sid, environ, auth=None):
    """Clients send auth.token, the same bearer token as the REST API."""
    from auth import user_from_token

    try:
        user = await asyncio.to_thread(user_from_token, (auth or {}).get("token") or "")
    except Exception:
        raise ConnectionRefusedError("unauthorized")
    sessions[sid] = WaveformSession(sid, user)


@sio.event
async def waveform(sid, channel):
    session = sessions.get(sid)
    if not session or not isinstance(channel, str) or not CHANNEL.fullmatch(channel):
        return
    session.channels.add(channel)
    session.pending.add(channel)
    session.changed.set()


@sio.event
async def unwatch_waveform(sid, channel):
    if not isinstance(channel, str):
        return
    session = sessions.get(sid)
    if session:
        session.channels.discard(channel)
        session.pending.discard(channel)
    await _leave(sid, channel)


async def _leave(sid, channel):
    feed = feeds.get(channel)
    if feed is None:
        return
    feed.members.discard(sid)
    if not feed.members:
        del feeds[channel]
        feed.task.cancel()
        await asyncio.gather(feed.task, return_exceptions=True)


@sio.event
async def disconnect(sid, reason=None):
    session = sessions.pop(sid, None)
    if session:
        session.task.cancel()
        await asyncio.gather(session.task, return_exceptions=True)
        for channel in tuple(session.channels):
            await _leave(sid, channel)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8004)
