"""One blocking worker per SeedLink server. A reconnect only affects that worker."""
import asyncio
import json
import logging
import math
import os
import threading
import time
from pathlib import Path

from dotenv import load_dotenv
from kafka import KafkaProducer
from obspy.clients.seedlink.easyseedlink import EasySeedLinkClient
from pymongo import MongoClient

from configuration.docker_conf import get_replica_id
from configuration.redis import publish_redis_message, store_redis_message

load_dotenv()
log = logging.getLogger("seedlink")
RECONNECT_SEC = 15
RELOAD_CHECK_SEC = 60
MAX_CLIENT_PROCESS = 60
MAX_SILENCE_SEC = 180
MAX_LIVE_AGE_SEC = 300
HEARTBEAT = Path("/tmp/seedlink-delivered")
WAVEFORM_TOPIC = os.getenv("waveform_topic", "waveform_seedlink")


def active_stations(db):
    """Only enabled live stations. Upload metadata must never create subscriptions."""
    enabled = db.org_stations.distinct("station_id", {"enabled": True})
    if not enabled:
        return []
    rows = db.station.find({"_id": {"$in": enabled}}, {
        field: 1 for field in ("network", "code", "server_seedlink", "channel", "location", "longitude", "latitude")
    })
    stations = [s for s in rows if s.get("network") and s.get("code") and s.get("server_seedlink")
                and isinstance(s.get("channel"), list) and any(s["channel"])]
    if len(stations) < len(enabled):
        log.warning("Skipping %s incomplete station configurations", len(enabled) - len(stations))
    return sorted(stations, key=lambda row: str(row["_id"]))


def packets_by_server(stations, replica_id, replicas):
    """Stable, non-overlapping slices for each upstream, even when Mongo returns a different order."""
    groups = {}
    for s in stations:
        groups.setdefault(s["server_seedlink"], []).append(s)
    for server, group in groups.items():
        group.sort(key=lambda s: (s["network"], s["code"], s.get("location") or ""))
        if replica_id is not None:
            size = math.ceil(len(group) / replicas)
            first = (int(replica_id) - 1) * size
            group = group[first:first + size]
        for i in range(0, len(group), MAX_CLIENT_PROCESS):
            yield server, group[i:i + MAX_CLIENT_PROCESS]


def encode(trace, station):
    stats = trace.stats
    return json.dumps({
        "date": str(stats.starttime)[:10], "starttime": str(stats.starttime),
        "endtime": str(stats.endtime), "sampling_rate": stats.sampling_rate, "delta": stats.delta,
        "location": stats.location or "", "location_database": station.get("location") or "",
        "longitude": station.get("longitude"), "latitude": station.get("latitude"),
        "npts": stats.npts, "station": stats.station, "network": stats.network,
        "channel": stats.channel, "expiration_timestamp": int(time.time()) + 1800,
        "waveform": trace.data.tolist(),
    })


class MySeedLinkClient(EasySeedLinkClient):
    def __init__(self, server, stations, producer):
        super().__init__(server, autoconnect=False)
        # ObsPy counts serial selector negotiation against the first collect timeout.
        # Keep the socket inactivity timeout separate from this whole-call budget.
        self.conn.timeout = max(60, 30 + 2 * len(stations))
        self.conn.set_net_timeout(60)
        self.producer = producer
        self.last_delivery = None
        self.stations = {(s["network"], s["code"]): s for s in stations}

    def start(self):
        self.connect()
        for (network, code), station in self.stations.items():
            for channel in station["channel"]:
                self.select_stream(network, code, (station.get("location") or "") + channel)
        self.run()

    def on_seedlink_error(self):
        raise ConnectionError("SeedLink ERROR response")

    def on_data(self, trace):
        # Keep the order per source. Do not enqueue unbounded futures, especially during a broker outage.
        stats = trace.stats
        station = self.stations.get((stats.network, stats.station))
        if station is None or not stats.npts:
            return
        key = f"{stats.network}.{stats.station}"
        channel = f"{key}.{station.get('location') or ''}.{stats.channel}"
        raw = encode(trace, station)
        age = time.time() - float(stats.endtime)
        if age < -5:
            log.warning("Discarding future waveform for %s", channel)
            return
        if age > MAX_LIVE_AGE_SEC:
            # Keep delayed packets for the correct UTC archive day only.
            store_redis_message("ori_" + channel, raw)
            return
        try:
            ack = self.producer.send(WAVEFORM_TOPIC, raw.encode(), key=key.encode())
            ack.get(timeout=10)
        except Exception as exc:
            # Keep the display and archive available during a broker failure. Do not mark delivery healthy.
            log.error("Kafka delivery failed for %s (%s)", channel, type(exc).__name__)
            delivered = False
        else:
            delivered = True
        try:
            store_redis_message("ori_" + channel, raw)
            if stats.sampling_rate > 5 and stats.npts > 1:
                trace.interpolate(sampling_rate=5)
            publish_redis_message(channel, encode(trace, station))
        except Exception as exc:
            log.error("Waveform storage failed for %s (%s)", channel, type(exc).__name__)
            return
        if delivered and -5 <= time.time() - float(stats.endtime) <= 60:
            HEARTBEAT.touch()
            if self.last_delivery is not None:
                self.last_delivery["at"] = time.time()


def batch_run_client(server, stations, producer, last_delivery=None):
    while True:
        client = None
        try:
            client = MySeedLinkClient(server, stations, producer)
            client.last_delivery = last_delivery
            client.start()
        except Exception as exc:
            log.warning("SeedLink interrupted (%s); retrying %s stations in %ds",
                        type(exc).__name__, len(stations), RECONNECT_SEC)
        finally:
            if client is not None:
                try:
                    client.close()
                except Exception as exc:
                    log.warning("SeedLink close failed (%s)", type(exc).__name__)
        # Applies to normal end of stream, constructor failures and disconnects alike.
        time.sleep(RECONNECT_SEC)


def stalled(now, started, last_success):
    return now - max(started, last_success) >= MAX_SILENCE_SEC


async def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    logging.getLogger("kafka").setLevel(logging.WARNING)
    HEARTBEAT.unlink(missing_ok=True)
    db = MongoClient(os.getenv("database_host", "mongodb"), int(os.getenv("database_port", "27017")),
                     serverSelectionTimeoutMS=5000, socketTimeoutMS=5000)[os.environ["database_name"]]
    stations = active_stations(db)
    batches = list(packets_by_server(stations, get_replica_id(), int(os.getenv("seedlink_replica_count", "2"))))
    workers = []
    deliveries = []
    if batches:
        producer = KafkaProducer(bootstrap_servers=f"{os.environ['kafka_host']}:{os.environ['kafka_port']}",
                                 max_block_ms=10000)
        for server, group in batches:
            delivery = {"at": 0.0}
            deliveries.append(delivery)
            worker = threading.Thread(target=batch_run_client, args=(server, group, producer, delivery), daemon=True)
            worker.start()
            workers.append(worker)
    log.info("Started %s connections for %s stations", len(workers), sum(len(g) for _, g in batches))
    started = time.time()
    last_check = started
    while True:
        await asyncio.sleep(10)
        now = time.time()
        if not workers:
            HEARTBEAT.touch()  # Nothing assigned to this replica.
        elif any(not w.is_alive() for w in workers) or stalled(
            now, started, HEARTBEAT.stat().st_mtime if HEARTBEAT.exists() else 0
        ):
            log.error("Worker stopped or no fresh delivery to Kafka and Redis for %ss, restarting", MAX_SILENCE_SEC)
            os._exit(1)  # A worker can be blocked in native I/O. Compose restarts this replica only.
        if now - last_check >= RELOAD_CHECK_SEC:
            last_check = now
            try:
                for index, delivery in enumerate(deliveries):
                    if stalled(now, started, delivery["at"]):
                        log.warning("Connection %d has no fresh delivery for at least %ss", index + 1, MAX_SILENCE_SEC)
                changed = active_stations(db) != stations
            except Exception as exc:
                log.warning("Station reload check failed (%s)", type(exc).__name__)
                continue
            if changed:
                log.info("Station configuration changed, reloading")
                os._exit(0)
