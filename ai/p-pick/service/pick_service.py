import os, redis, pymongo, time, json, gc
import numpy as np
# Force CPU-only + quiet logs for lightweight Docker-in-Docker environment
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
os.environ.setdefault("TF_FORCE_GPU_ALLOW_GROWTH", "false")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
import tensorflow as tf
from obspy import UTCDateTime, Trace
from dotenv import load_dotenv
from kafka import KafkaConsumer, KafkaProducer
from multiprocessing.pool import ThreadPool
from flask import Flask, request, jsonify
from bson import ObjectId

from utils.messaging import json_serializer, \
                            send_picks_to_kafka, \
                            send_picks_to_db, \
                            send_arrival_picks

from utils.preprocessing import trace_processing,\
                                single_channel_processing
from utils.tiers import StationBuffer, enrich_pick

from seisra_pipeline.context import LaneDirectory, ctx_from_lane, enabled, result_fields, stage_params
from seisra_pipeline.registry import keras_path
from config import *


app = Flask(__name__)

# Clients are instantiated lazily to survive gunicorn fork.
# Module-level instantiation breaks ThreadPool after fork (threads don't survive fork).
redis_client = None
producer = None
mongodb_client = None
db = None
pick_col = None
station_col = None
pool = None
lanes = None
buffer = None

def _init_clients():
    """Initialize clients inside the worker process, AFTER fork."""
    global redis_client, producer, mongodb_client, db, pick_col, station_col, pool, lanes, buffer
    if redis_client is not None:
        return
    print("[pick_service] Initializing clients in worker process...")
    print(f"[pick_service] Kafka {KAFKA_HOST}:{KAFKA_PORT} pick_topic={PICK_TOPIC!r}")
    redis_client = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=0)
    producer = KafkaProducer(
        bootstrap_servers=[f"{KAFKA_HOST}:{KAFKA_PORT}"],
        acks=1,
        retries=3,
        request_timeout_ms=30000,
    )
    mongodb_client = pymongo.MongoClient(
        host=MONGO_HOST,
        port=int(MONGO_PORT),
        directConnection=True,
    )
    db = mongodb_client[DB_NAME]
    pick_col = db['pick']
    station_col = db['station']
    pool = ThreadPool(min(MAX_WORKERS, 10))
    lanes = LaneDirectory(db)
    buffer = StationBuffer(redis_client)
    print("[pick_service] Clients initialized.")

BUILTIN_MODEL = "./models/cnnset_8s_20hz_0.h5"
models = {}  # path -> loaded keras model

def _load_model(tier):
    """Lazy-load the tier's CNN (a registered model file, else the builtin one) on first use,
    so the service boots fast and skips GPU detection during startup."""
    path = keras_path('p_pick', tier, BUILTIN_MODEL)
    if path not in models:
        print(f"Loading TF model {path} ...")
        models[path] = tf.keras.models.load_model(path, compile=False)
    return models[path]

def waveform_station(data):
    """Resolve the input station, including when another org uploaded the same NET.STA."""
    query = {'network': data['network'], 'code': data['station']}
    ctx = data.get('pipeline_ctx')
    if ctx and ctx.get('source') == 'sandbox':
        owners = result_fields(ctx)['org_ids']
        if data.get('station_id'):
            query['_id'] = ObjectId(data['station_id'])
        # A selected FDSN station is explicit. ZIP metadata is private to the uploading org.
        return station_col.find_one({**query, 'owner_org_id': {'$in': owners}}) or station_col.find_one(
            {**query, 'owner_org_id': None})
    watched = [sid for lane in lanes.lanes() for sid in lane.get('stations', [])]
    return station_col.find_one({**query, '_id': {'$in': watched}})


def task(message):
    try:
        data = json_serializer(message)

        # Get station metadata
        station_metadata = {key: data[key] for key in ['network', 'station']}
        station_as_key = ".".join(station_metadata.values())
        
        # Filter out missing station
        db_station = waveform_station(data)

        if db_station == None:
            print("Station not found:", station_metadata)
            return

        # A Workbench run carries its own context; live data runs once per lane watching the station
        ctx_in = data.get('pipeline_ctx')
        contexts = [ctx_in] if ctx_in else [ctx_from_lane(lane) for lane in lanes.for_station(db_station['_id'])]
        if not contexts:
            return 0
        scope = ctx_in['run_id'] if ctx_in else 'live'

        trace = trace_processing(data, SAMPLE_RATE)
        component = trace.stats.channel[-1]
        samples = trace.data.tolist()
        buffer.append(scope, station_as_key, component, trace.stats.starttime, samples)  # Phase Arrival reads it too

        for ctx in contexts:
            if not enabled(ctx, 'p_pick'):
                continue
            params = stage_params(ctx, 'p_pick')
            if component not in params['channels']:
                continue
            started = time.perf_counter()
            tier = ctx['tiers']['p_pick']
            _, candidates = single_channel_processing(
                trace, WINDOW_SIZE, CENTER, params['ncheck'], redis_client,
                threshold=params['aic_threshold'], prefix=f"{ctx['lane_id']}:",
            )
            picks = []
            for candidate in candidates:
                pick = enrich_pick(candidate['timestamp'], params, buffer, scope, station_as_key,
                                   lambda: _load_model(tier))
                if pick is not None:
                    picks.append({**pick, 'channel': trace.stats.channel})
            if not picks:
                continue
            print(trace.id, ctx['lane_id'], [p['timestamp'] for p in picks])
            latency_ms = (time.perf_counter() - started) * 1000
            pick_ids = send_picks_to_db(db_station, pick_col, picks, ctx, latency_ms)
            send_picks_to_kafka(db_station, picks, pick_ids, producer, ctx)
            if enabled(ctx, 'phase_arrival'):
                send_arrival_picks(db_station, picks, pick_ids, producer, ctx, scope)

        # Let Python collect normally. A full scan of the TensorFlow worker
        # for each waveform blocks the synchronous Kafka partition consumer.
        return 0
    except Exception as e:
        print("Error: ", e)
        import traceback
        traceback.print_exc()
        gc.collect()
        return e

@app.route('/hello', methods=['GET'])
def hello():
    # Create a response
    response = {
        "success": True,
        "code": 200,
        "message": "HELLO!",
    }
    print("Hello")
    return jsonify(response)

@app.route('/predict', methods=['POST'])
def process_waveform():
    if request.method == 'POST':
        try:
            _init_clients()
            message = request.get_json()
            result = pool.apply_async(task, (message,))
            # Wait for result with timeout to catch errors
            try:
                ret = result.get(timeout=300)  # 5 min for TF model load + heavy processing
                print(f"Task result: {ret}")
            except TimeoutError:
                print("Task timed out after 300s")
            except Exception as e:
                print(f"Task failed: {type(e).__name__}: {e}")
                import traceback
                traceback.print_exc()

            response = {
                "success": True,
                "code": 200,
                "message": "Message consumed successfully!",
            }
        except Exception as e:
            response = {
                "success": False,
                "code": 500,
                "message": str(e),
            }
        finally:
            return jsonify(response)

if __name__ == "__main__":
    print("Processing picking")
    app.run()
