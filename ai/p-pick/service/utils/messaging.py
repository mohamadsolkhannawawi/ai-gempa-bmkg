import json
from obspy import UTCDateTime
from config import *

from seisra_pipeline.context import result_fields
from seisra_pipeline.meta import execution_meta
from seisra_pipeline.profiles import unavailable

# Pick fields stored in MongoDB; the waveform window only travels in Kafka (LocMag needs it)
STORED_PICK_FIELDS = ("channel", "snr_db", "confidence", "pick_quality", "uncertainty_sec")


# Function to serialize data to JSON format
def json_serializer(message):
    if type(message)==type({}):
        return message
    elif type(message) == str:
        return json.loads(message)
    return json.loads(message.value.decode('utf-8'))


def _send(producer, topic, payload):
    producer.send(topic, json.dumps(payload, default=str).encode()).add_errback(
        lambda exc: print(f"[pick] kafka send to {topic} failed: {exc}")
    )


def send_picks_to_kafka(db_station, picks, pick_ids, producer, ctx):
    kafka_data = {
        'station_id': str(db_station['_id']),
        'network': db_station['network'],
        'station': db_station['code'],
        'picks': [
            {'_id': str(pick_ids[i]), **pick}
            for i, pick in enumerate(picks)
        ],
        'pipeline_ctx': ctx,
    }
    _send(producer, PICK_TOPIC, kafka_data)
    producer.flush(timeout=10)
    print(f"[pick] lane {ctx['lane_id']}: sent {len(picks)} pick(s) to topic {PICK_TOPIC}")


def send_picks_to_db(db_station, pick_col, picks, ctx, latency_ms=None):
    db_data = []
    for pick in picks:
        tier = ctx["tiers"]["p_pick"]
        if "window" not in pick:  # no buffered waveform around the pick: nothing to measure
            missing = unavailable("p_pick", tier, pick, "no_window")
        else:
            missing = {**unavailable("p_pick", tier, pick, "short_window", only=("snr_db",)),
                       **unavailable("p_pick", tier, pick, "no_horizontal", only=("uncertainty_sec",))}
        db_data.append({
            'station_id': db_station['_id'],
            'timestamp': UTCDateTime(pick['timestamp']).datetime,
            'created_at': UTCDateTime().now().datetime,
            **{k: pick[k] for k in STORED_PICK_FIELDS if k in pick},
            **result_fields(ctx),
            'execution_meta': execution_meta(ctx, "p_pick", metrics={"picks_detected": len(picks)},
                                             unavailable=missing, latency_ms=latency_ms),
        })
    return pick_col.insert_many(db_data).inserted_ids


def send_arrival_picks(db_station, picks, pick_ids, producer, ctx, scope):
    """Tell Phase Arrival which picks to refine; it reads the waveform from the shared station buffer."""
    for pick_id, pick in zip(pick_ids, picks):
        _send(producer, ARRIVAL_WAVEFORM_TOPIC, {
            'type': 'pick',
            'scope': scope,
            'pick_id': str(pick_id),
            'station_id': str(db_station['_id']),
            'network': db_station['network'],
            'station': db_station['code'],
            'timestamp': pick['timestamp'],
            'pipeline_ctx': ctx,
        })
    producer.flush(timeout=10)
