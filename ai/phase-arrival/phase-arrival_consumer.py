import os
os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['MPLBACKEND'] = 'Agg'
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import json
import time
import traceback
from datetime import datetime

import numpy as np
import pymongo
import redis
from bson import ObjectId
from dotenv import load_dotenv
from kafka import KafkaConsumer, KafkaProducer
from obspy import UTCDateTime
from obspy.signal.trigger import ar_pick

from seisra_pipeline.buffer import SAMPLE_RATE, StationBuffer
from seisra_pipeline.context import result_fields, stage_params
from seisra_pipeline.meta import execution_meta
from seisra_pipeline.profiles import unavailable
from seisra_pipeline.registry import adapter

# Phase Arrival per tier (DESIGN §5.2): low confirms the P pick; medium and up run the ObsPy
# AR picker on Z/N/E for P and S; high adds an S-P consistency check; extra_high repeats the
# picker over several frequency bands and reports the spread as dt_p / dt_s.

load_dotenv("./.env")
KAFKA_HOST = os.getenv("kafka_host")
KAFKA_PORT = os.getenv("kafka_port")
REDIS_HOST = os.getenv("redis_host")
REDIS_PORT = os.getenv("redis_port")
MONGO_HOST = os.getenv("database_host")
MONGO_PORT = os.getenv("database_port")
DB_NAME = os.getenv("database_name")
ARRIVAL_WAVEFORM_TOPIC = os.getenv("arrival_waveform_topic")
ARRIVAL_PICK_TOPIC = os.getenv("arrival_pick_topic")

ARRIVAL_PICK_TTL = 60  # LocMag polls arrival_pick:{pick_id}
PENDING_TTL = 300
GIVE_UP_SEC = 90  # process with the data there is when the full window never arrives
# A Workbench run's data ends when the runner has published it: once a run's station buffer has
# not grown for this long, its pending picks are processed with the data there is. Waiting the
# live GIVE_UP_SEC instead outlasted the runner's quiet check and left the run without arrivals.
SANDBOX_STALL_SEC = 20
P_TOLERANCE_SEC = 2.0
POLL_MS = 500

print(f"[PhaseArrival] Kafka {KAFKA_HOST}:{KAFKA_PORT}, topic {ARRIVAL_WAVEFORM_TOPIC} -> {ARRIVAL_PICK_TOPIC}")
arrival_waveform_consumer = KafkaConsumer(
    ARRIVAL_WAVEFORM_TOPIC,
    bootstrap_servers=f"{KAFKA_HOST}:{KAFKA_PORT}",
    group_id=os.getenv("phase_arrival_group", "seisra-phase-arrival"),
    request_timeout_ms=30000,
    api_version_auto_timeout_ms=30000,
)
producer = KafkaProducer(bootstrap_servers=f"{KAFKA_HOST}:{KAFKA_PORT}")
redis_client = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=0)
mongodb_client = pymongo.MongoClient(host=MONGO_HOST, port=int(MONGO_PORT), directConnection=True)
db = mongodb_client[DB_NAME]
arrival_col = db['arrival']
buffer = StationBuffer(redis_client)
_buffer_seen = {}  # (scope, station_key) -> (buffer end time, when that end was first seen)


def pending_key(scope, station_key):
    return f"pa:pending:{scope}:{station_key}"


# ObsPy's C AR picker corrupts the heap on some live windows (a strong onset or spike close to the
# window end): "double free or corruption", the process aborts with exit 134 and restarts in a loop.
# It therefore runs in a child process; a crash there costs only that band, not the worker.
AR_PICK_TIMEOUT_SEC = 30


def isolated_ar_pick(*args):
    """ar_pick(*args, s_pick=True) in a forked child; RuntimeError when the child dies."""
    read_fd, write_fd = os.pipe()
    pid = os.fork()
    if pid == 0:  # child: compute, send two floats, leave without running any parent cleanup
        status = 1
        try:
            os.close(read_fd)
            p, s = ar_pick(*args, s_pick=True)
            os.write(write_fd, json.dumps([float(p), float(s)]).encode())
            status = 0
        finally:
            os._exit(status)
    os.close(write_fd)
    chunks, deadline = [], time.monotonic() + AR_PICK_TIMEOUT_SEC
    with os.fdopen(read_fd, "rb") as pipe:
        while time.monotonic() < deadline:
            done, status = os.waitpid(pid, os.WNOHANG)
            if done:
                chunks.append(pipe.read())
                break
            time.sleep(0.005)
        else:
            os.kill(pid, 9)
            os.waitpid(pid, 0)
            raise RuntimeError("AR picker timed out on this window")
    if status != 0 or not chunks[0]:
        raise RuntimeError(f"AR picker aborted on this window (wait status {status})")
    p, s = json.loads(chunks[0])
    return p, s


def pick_times(window, params, t0):
    """(P, S, dP, dS) as UTCDateTime / seconds from the AR picker; None where not computed."""
    bands = params.get("bands") or [[params["f1"], params["f2"]]]
    # live buffers fill per component; ar_pick needs three traces of the same length
    n = min(len(window[c]) for c in ("Z", "N", "E"))
    z, north, east = (np.ascontiguousarray(window[c][:n], dtype=np.float32) for c in ("Z", "N", "E"))
    p_values, s_values = [], []
    for f1, f2 in bands:
        try:
            p, s = isolated_ar_pick(z, north, east, SAMPLE_RATE, f1, f2,
                                    params["lta_p"], params["sta_p"], params["lta_s"], params["sta_s"],
                                    params["m_p"], params["m_s"], params["l_p"], params["l_s"])
        except Exception as exc:  # flat or too short data: this band gives nothing
            print(f"[PhaseArrival] ar_pick failed for band {f1}-{f2}: {exc}")
            continue
        p_values.append(p)
        if s and s > p:
            s_values.append(s)
    if not p_values:
        return None, None, None, None
    p_time = t0 + float(np.median(p_values))
    s_time = t0 + float(np.median(s_values)) if s_values else None
    dp = ds = None
    if len(bands) > 1:
        dp = round(max(float(np.std(p_values)), 1.0 / SAMPLE_RATE), 3)
        if len(s_values) > 1:
            ds = round(max(float(np.std(s_values)), 1.0 / SAMPLE_RATE), 3)
    return p_time, s_time, dp, ds


def refine(pick, params, window, t0):
    """Arrivals for one pick: [(phase, UTCDateTime, extra fields)]."""
    aic_p = UTCDateTime(pick['timestamp'])
    if params["algorithm"] == "p_only" or not all(c in window for c in ("Z", "N", "E")):
        return [("P", aic_p, {"p_source": "p_pick"})]  # without horizontals no S can be computed
    p_time, s_time, dp, ds = pick_times(window, params, t0)
    p_fields = {"p_source": "ar_pick"}
    if p_time is None or abs(p_time - aic_p) > P_TOLERANCE_SEC:
        p_time, p_fields = aic_p, {"p_source": "p_pick"}
    elif dp is not None:
        p_fields["dt_p"] = dp
    arrivals = [("P", p_time, p_fields)]
    if s_time is not None:
        sp = s_time - p_time
        if "sp_min_sec" in params and not (params["sp_min_sec"] <= sp <= params["sp_max_sec"]):
            return arrivals  # S fails the consistency check: not reported
        s_fields = {}
        if "sp_min_sec" in params:
            s_fields["sp_interval"] = round(sp, 3)
        if ds is not None:
            s_fields["dt_s"] = ds
        arrivals.append(("S", s_time, s_fields))
    return arrivals


def run_tier(pick, params, window, t0):
    """Arrivals from the tier's registered adapter (same arguments and return as `refine`), else builtin."""
    custom = adapter("phase_arrival", pick['pipeline_ctx']['tiers']['phase_arrival'])
    return (custom or refine)(pick, params, window, t0)


def emit(pick, arrivals, latency_ms=None):
    ctx = pick['pipeline_ctx']
    metrics = {"s_detected": any(a[0] == "S" for a in arrivals)}
    out = []
    for phase, when, fields in arrivals:
        tier = ctx['tiers']['phase_arrival']
        if phase == "P":  # P taken over from the pick (no horizontals or AR picker off target): no band spread
            missing = unavailable("phase_arrival", tier, fields, "p_from_pick" if fields.get("p_source") == "p_pick" else "not_computed", only=("dt_p",))
        else:
            missing = unavailable("phase_arrival", tier, fields, "s_single_band", only=("sp_interval", "dt_s"))
        meta = execution_meta(ctx, "phase_arrival", metrics=metrics, unavailable=missing, latency_ms=latency_ms)
        doc = {
            "pick_source_id": ObjectId(pick['pick_id']),
            "station_id": ObjectId(pick['station_id']),
            "timestamp": when.datetime,
            "phase_type": phase,
            "modified_by": None,
            "created_at": UTCDateTime().now().datetime,
            **fields,
            **result_fields(ctx),
            "execution_meta": meta,
        }
        arrival_id = arrival_col.insert_one(doc).inserted_id
        out.append({"_id": str(arrival_id), "timestamp": str(when), "type": phase, "modified_by": None, **fields})
    kafka_data = {
        'pick_source_id': pick['pick_id'],
        'station_id': pick['station_id'],
        'network': pick['network'],
        'station': pick['station'],
        'picks': out,
        'pipeline_ctx': ctx,
    }
    redis_client.set(f"arrival_pick:{pick['pick_id']}", json.dumps(kafka_data), ARRIVAL_PICK_TTL)
    producer.send(ARRIVAL_PICK_TOPIC, json.dumps(kafka_data).encode())
    print(f"[PhaseArrival] lane {ctx['lane_id']} pick {pick['pick_id']}: {[a[0] for a in arrivals]}")


def evaluate(scope, station_key, now=None):
    """Process pending picks of a station whose window [pick - before, pick + after] is in the buffer."""
    now = now or time.time()
    key = pending_key(scope, station_key)
    newest = buffer.end_time(scope, station_key)
    stalled = False
    if scope != "live":
        seen_end, since = _buffer_seen.get((scope, station_key), (None, now))
        if newest != seen_end:
            since = now
            _buffer_seen[(scope, station_key)] = (newest, since)
        stalled = now - since >= SANDBOX_STALL_SEC
    for pick_id, raw in redis_client.hgetall(key).items():
        pick = json.loads(raw)
        params = stage_params(pick['pipeline_ctx'], "phase_arrival")
        t_pick = UTCDateTime(pick['timestamp'])
        t0 = t_pick - params["window_before_sec"]
        complete = newest is not None and newest >= t_pick + params["window_after_sec"]
        if not complete and not stalled and now - pick['received_at'] < GIVE_UP_SEC:
            continue
        n = int((params["window_before_sec"] + params["window_after_sec"]) * SAMPLE_RATE)
        window = buffer.window(scope, station_key, t0, n, pad=False)
        if window and min(len(v) for v in window.values()) < int(params["lta_s"] * SAMPLE_RATE) * 2:
            window = {}  # too little data for the AR picker
        started = time.perf_counter()
        arrivals = run_tier(pick, params, window, t0)
        emit(pick, arrivals, (time.perf_counter() - started) * 1000)
        redis_client.hdel(key, pick_id)


def consume(message_value):
    data = json.loads(message_value)
    if data.get('type') != 'pick':
        return None  # older message formats are ignored
    params = stage_params(data['pipeline_ctx'], "phase_arrival")
    if params["algorithm"] == "p_only":
        started = time.perf_counter()
        arrivals = run_tier(data, params, {}, None)
        emit(data, arrivals, (time.perf_counter() - started) * 1000)
        return None
    station_key = f"{data['network']}.{data['station']}"
    data['received_at'] = time.time()
    key = pending_key(data['scope'], station_key)
    redis_client.hset(key, data['pick_id'], json.dumps(data))
    redis_client.expire(key, PENDING_TTL)
    return data['scope'], station_key


def pending_stations():
    for key in redis_client.scan_iter("pa:pending:*"):
        _, _, scope, station_key = key.decode().split(":", 3)
        yield scope, station_key


if __name__ == "__main__":
    print(f"[PhaseArrival] Starting at {datetime.now()}")
    while True:
        try:
            batch = arrival_waveform_consumer.poll(timeout_ms=POLL_MS)
            for records in batch.values():
                for record in records:
                    consume(record.value.decode())
            for scope, station_key in pending_stations():
                evaluate(scope, station_key)
        except Exception as e:
            print("Error arrival consumer: ", e)
            traceback.print_exc()
