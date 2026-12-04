import json
from types import SimpleNamespace

from bson import ObjectId

from conftest import load_worker

arrival = load_worker("phase-arrival/phase-arrival_consumer.py", "phase_arrival_consumer")


def test_new_chunk_is_appended_to_cached_waveform():
    pick_id, station_id = str(ObjectId()), str(ObjectId())
    cached = [float(i) for i in range(100)]
    arrival.redis_client.set(
        f"arrival_waveform:IA.MNAI_{pick_id}",
        json.dumps(
            {
                "station_id": station_id,
                "network": "IA",
                "station": "MNAI",
                "starttime": "2026-12-04T01:00:00.000000Z",
                "delta": 0.05,
                "waveform": {"Z": cached},
            }
        ),
    )
    chunk = [1000.0 + i for i in range(100)]
    message = {"network": "IA", "station": "MNAI", "channel": "BHZ", "waveform": chunk}

    arrival.consume_arrival_waveform(SimpleNamespace(value=json.dumps(message).encode()))

    topic, value = arrival.producer.sent[-1]
    sent = json.loads(value)["waveform"]["Z"]
    assert len(sent) == arrival.WINDOW_SIZE
    assert sent[:100] == cached
    assert sent[100:] == chunk[: arrival.WINDOW_SIZE - 100]
