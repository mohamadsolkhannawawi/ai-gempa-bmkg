"""Load an AI worker module without Kafka, Redis, MongoDB or TensorFlow.

Every worker connects to its services at import time, so the clients are swapped for
in-memory fakes before the module is executed."""
import importlib.util
import os
import sys
import types
from pathlib import Path
from unittest import mock

import fakeredis
import mongomock

AI_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AI_DIR / "shared"))  # seisra_pipeline, mounted at /opt/seisra in containers


def ctx(lane="lane-1", source="live", run_id=None, **tiers):
    """A pipeline_ctx with the given tiers enabled (others disabled)."""
    return {
        "lane_id": lane, "org_ids": ["6b0000000000000000000001"], "run_id": run_id, "source": source,
        "profile_version": 1, "mode": "custom", "preset": None,
        "stages": [s for s in ("p_pick", "phase_arrival", "association", "locmag") if s in tiers],
        "tiers": tiers, "tier_status": {s: "available" for s in tiers}, "weight": 8, "billing_weight": 8, "degraded": None,
    }

os.environ.update(
    {
        "kafka_host": "kafka",
        "kafka_port": "9092",
        "redis_host": "localhost",
        "redis_port": "6379",
        "database_host": "localhost",
        "database_port": "27017",
        "database_name": "seisra-test",
        "pick_topic": "pick",
        "cluster_topic": "cluster",
        "arrival_pick_topic": "arrival_pick",
        "arrival_waveform_topic": "arrival_waveform",
        "event_topic": "event",
        "waveform_topic": "waveform_seedlink",
    }
)


class FakeProducer:
    def __init__(self, *args, **kwargs):
        self.sent = []

    def send(self, topic, value=None, **kwargs):
        self.sent.append((topic, value))

    def flush(self, *args, **kwargs):
        pass


class FakeConsumer:
    created = []  # (topics, kwargs) of every consumer a worker builds

    def __init__(self, *topics, **kwargs):
        FakeConsumer.created.append((topics, kwargs))

    def __iter__(self):
        return iter(())


def load_worker(relative_path, name):
    """Import ai/<relative_path> as module `name` with fake infrastructure clients."""
    tf_stub = types.ModuleType("tensorflow")
    tf_stub.keras = mock.MagicMock()
    server = fakeredis.FakeServer()
    mongo = mongomock.MongoClient()
    patches = [
        mock.patch.dict(sys.modules, {"tensorflow": tf_stub}),
        mock.patch("kafka.KafkaProducer", FakeProducer),
        mock.patch("kafka.KafkaConsumer", FakeConsumer),
        mock.patch("redis.Redis", lambda *a, **k: fakeredis.FakeRedis(server=server)),
        mock.patch("pymongo.MongoClient", lambda *a, **k: mongo),
        mock.patch("joblib.load", mock.MagicMock()),
    ]
    for p in patches:
        p.start()
    try:
        path = AI_DIR / relative_path
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        cwd = os.getcwd()
        os.chdir(path.parent)  # workers read ./.env and ./models relative to their folder
        sys.path.insert(0, str(path.parent))  # and import siblings such as config, utils
        try:
            spec.loader.exec_module(module)
        finally:
            sys.path.remove(str(path.parent))
            os.chdir(cwd)
    finally:
        for p in reversed(patches):
            p.stop()
    return module
