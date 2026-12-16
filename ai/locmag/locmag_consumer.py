import os
os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['MPLBACKEND'] = 'Agg'
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
os.environ.setdefault("TF_FORCE_GPU_ALLOW_GROWTH", "false")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import json
import math
import time
import traceback

import numpy as np
import pymongo
import redis
import tensorflow as tf
from bson import ObjectId
from dotenv import load_dotenv
from joblib import load
from kafka import KafkaConsumer, KafkaProducer
from obspy.geodetics import FlinnEngdahl
from obspy import UTCDateTime

from seisra_pipeline.context import enabled, result_fields, stage_params
from seisra_pipeline.meta import execution_meta
from seisra_pipeline.profiles import unavailable
from seisra_pipeline.registry import adapter, keras_path

# LocMag per tier (DESIGN §5.2). Every tier uses the CNN on the 8 s, 3-component window each
# pick carries (P-Pick puts it there, so LocMag also runs when Phase Arrival is off):
#   low: one pass on the first station, depth fixed;  medium: one pass with the scaler;
#   high: one pass per station, weighted mean, spread -> erh/erz/magnitude uncertainty;
#   extra_high: bootstrap over stations and pick-time jitter -> error ellipse.

load_dotenv("./.env")
KAFKA_HOST = os.getenv("kafka_host")
KAFKA_PORT = os.getenv("kafka_port")
REDIS_HOST = os.getenv("redis_host")
REDIS_PORT = os.getenv("redis_port")
MONGO_HOST = os.getenv("database_host")
MONGO_PORT = os.getenv("database_port")
DB_NAME = os.getenv("database_name")
CLUSTER_TOPIC = os.getenv("cluster_topic")
EVENT_TOPIC = os.getenv("event_topic")

SAMPLE_RATE = 20
WINDOW = 160  # model input: 160 x 3
MODEL_PATH = "./models/cnnset_locmag_new.h5"
SCALER_PATH = "./models/minmax_scaler_new.joblib"
DEGRE_CONVERSION = 111.139
ARRIVAL_WAIT_SEC = 40  # how long to wait for Phase Arrival when it is enabled
ARRIVAL_POLL_SEC = 0.5
CHI2_2D = {0.68: 2.279, 0.9: 4.605, 0.95: 5.991, 0.99: 9.210}  # chi-square, 2 degrees of freedom

redis_client = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=0)
mongodb_client = pymongo.MongoClient(host=MONGO_HOST, port=int(MONGO_PORT), directConnection=True)
db = mongodb_client[DB_NAME]
event_col = db['event']
magnitude_col = db['magnitude']
producer = KafkaProducer(bootstrap_servers=[f"{KAFKA_HOST}:{KAFKA_PORT}"])
cluster_consumer = KafkaConsumer(CLUSTER_TOPIC,
                                 bootstrap_servers=f"{KAFKA_HOST}:{KAFKA_PORT}",
                                 group_id=os.getenv("locmag_group", "seisra-locmag"),
                                 auto_offset_reset='latest',
                                 enable_auto_commit=True)
scaler = load(SCALER_PATH)
tf_models = {}  # path -> loaded keras model


def _load_tf_model(tier=None):
    """Lazy-load the tier's CNN (a registered model file, else the builtin one) to avoid GPU
    detection during startup. A registered model must keep the builtin's input and output shape."""
    path = keras_path('locmag', tier, MODEL_PATH) if tier else MODEL_PATH
    if path not in tf_models:
        tf_models[path] = tf.keras.models.load_model(path, compile=False)
    return tf_models[path]


def resolve_station(ctx, pick):
    """Read current, visible metadata. Only legacy picks can omit the station ID."""
    query = {'network': pick['network'], 'code': pick['station'],
             'owner_org_id': {'$in': [None, *result_fields(ctx)['org_ids']]}}
    station_id = pick.get('station_id')
    if station_id is not None:
        if not ObjectId.is_valid(station_id):
            return None
        query['_id'] = ObjectId(station_id)
    return db['station'].find_one(query, {'latitude': 1, 'longitude': 1})


def window_array(window: dict, shift: int = 0) -> np.ndarray:
    """(160, 3) Z/N/E array; a missing component repeats Z (as before). `shift` moves the pick by samples."""
    base = window.get('Z') or next(iter(window.values()))
    rows = np.stack([np.asarray(window.get(c, base), dtype=float)[:WINDOW] for c in ('Z', 'N', 'E')], axis=-1)
    if len(rows) < WINDOW:
        rows = np.pad(rows, ((0, WINDOW - len(rows)), (0, 0)), mode='edge')
    if shift:
        rows = np.roll(rows, shift, axis=0)
        if shift > 0:
            rows[:shift] = rows[shift]
        else:
            rows[shift:] = rows[shift - 1]
    return (rows - rows[0]) / 1000  # same normalisation as the previous LocMag


def predict(arrays, tier=None):
    """[dx_km, dy_km, depth_km, magnitude, origin_offset_s] for each (160, 3) array."""
    output = _load_tf_model(tier).predict(np.stack(arrays), verbose=0)
    return scaler.inverse_transform(output)


def to_estimate(pick, prediction):
    lat0, lon0 = pick['coords']
    return {
        'longitude': lon0 + prediction[0] / DEGRE_CONVERSION,
        'latitude': lat0 + prediction[1] / DEGRE_CONVERSION,
        'depth': float(prediction[2]),
        'mag': float(prediction[3]),
        'origin_time': UTCDateTime(pick['timestamp']) - float(prediction[4]),
    }


def km_offsets(estimates, centre):
    """(east_km, north_km) of each estimate from `centre`."""
    lat0 = math.radians(centre['latitude'])
    return np.array([[(e['longitude'] - centre['longitude']) * DEGRE_CONVERSION * math.cos(lat0),
                      (e['latitude'] - centre['latitude']) * DEGRE_CONVERSION] for e in estimates])


def weighted_mean(estimates, weights):
    w = np.asarray(weights, dtype=float)
    w = w / w.sum()
    out = {k: float(np.dot(w, [e[k] for e in estimates])) for k in ('longitude', 'latitude', 'depth', 'mag')}
    out['origin_time'] = UTCDateTime(float(np.dot(w, [e['origin_time'].timestamp for e in estimates])))
    return out


def locate(params, picks, tier=None):
    """Location, depth, magnitude and the tier's extra fields."""
    algorithm = params['algorithm']
    # one station gives no spread to measure: the error fields are left out (reason min_stations)
    if algorithm in ('cnn_single', 'cnn_scaled') or len(picks) < 2:
        first = picks[0]
        result = to_estimate(first, predict([window_array(first['window'])], tier)[0])
        if algorithm == 'cnn_single':
            result['depth'] = float(params['fixed_depth_km'])
            result['depth_fixed'] = True
        else:
            result['station_magnitude'] = [{'station': f"{first['network']}.{first['station']}", 'value': round(result['mag'], 2)}]
        return result

    single = [to_estimate(p, pred) for p, pred in zip(picks, predict([window_array(p['window']) for p in picks], tier))]
    weights = [p.get('confidence', 1.0) for p in picks]
    if algorithm == 'cnn_multi_station':
        result = weighted_mean(single, weights)
        offsets = km_offsets(single, result)
        result['erh_km'] = round(float(np.sqrt(np.average((offsets ** 2).sum(axis=1), weights=weights))), 2)
        result['erz_km'] = round(float(np.sqrt(np.average((np.array([e['depth'] for e in single]) - result['depth']) ** 2, weights=weights))), 2)
        result['mag_uncertainty'] = round(float(np.std([e['mag'] for e in single])), 2)
        result['station_magnitude'] = [{'station': f"{p['network']}.{p['station']}", 'value': round(e['mag'], 2)}
                                       for p, e in zip(picks, single)]
        return result

    # cnn_bootstrap
    rng = np.random.default_rng(int(UTCDateTime(picks[0]['timestamp']).timestamp))
    jitter = int(round(params['pick_jitter_sec'] * SAMPLE_RATE))
    draws = []
    for _ in range(params['n_bootstrap']):
        chosen = rng.integers(0, len(picks), len(picks))
        shifts = rng.integers(-jitter, jitter + 1, len(picks))
        arrays = [window_array(picks[i]['window'], int(s)) for i, s in zip(chosen, shifts)]
        estimates = [to_estimate(picks[i], pred) for i, pred in zip(chosen, predict(arrays, tier))]
        draws.append(weighted_mean(estimates, [weights[i] for i in chosen]))
    result = weighted_mean(draws, [1.0] * len(draws))
    offsets = km_offsets(draws, result)
    covariance = np.cov(offsets.T)
    eigenvalues, eigenvectors = np.linalg.eigh(covariance)
    scale = math.sqrt(CHI2_2D.get(params['confidence_level'], CHI2_2D[0.9]))
    major = int(np.argmax(eigenvalues))
    result['error_ellipse'] = {
        'major_km': round(scale * math.sqrt(max(eigenvalues[major], 0.0)), 2),
        'minor_km': round(scale * math.sqrt(max(eigenvalues[1 - major], 0.0)), 2),
        'azimuth_deg': round((math.degrees(math.atan2(eigenvectors[0, major], eigenvectors[1, major])) + 360) % 180, 1),
    }
    result['confidence_level'] = params['confidence_level']
    result['erh_km'] = round(float(np.sqrt(np.trace(covariance))), 2)
    result['erz_km'] = round(float(np.std([d['depth'] for d in draws])), 2)
    result['mag_uncertainty'] = round(float(np.std([d['mag'] for d in draws])), 2)
    result['station_residuals'] = [
        {'station': f"{p['network']}.{p['station']}", 'residual_km': round(float(np.hypot(*o)), 2)}
        for p, o in zip(picks, km_offsets(single, result))
    ]
    return result


def collect_arrivals(ctx, picks):
    """Phase Arrival results for the picks, or the P picks themselves when it is off."""
    if not enabled(ctx, 'phase_arrival'):
        return [{'_id': p['_id'], 'timestamp': p['timestamp'], 'type': 'P', 'arrival_source': 'p_pick'} for p in picks], 'p_pick'
    found = {}
    deadline = time.monotonic() + ARRIVAL_WAIT_SEC
    while len(found) < len(picks) and time.monotonic() < deadline:
        for p in picks:
            if p['_id'] not in found:
                raw = redis_client.get(f"arrival_pick:{p['_id']}")
                if raw is not None:
                    found[p['_id']] = json.loads(raw)['picks']
        if len(found) < len(picks):
            time.sleep(ARRIVAL_POLL_SEC)
    return [a for p in picks for a in found.get(p['_id'], [])], 'phase_arrival'


def process_cluster_data(cluster):
    ctx = cluster.get('pipeline_ctx')
    if not ctx or not enabled(ctx, 'locmag'):
        return None
    params = stage_params(ctx, 'locmag')
    picks = []
    for p in cluster['picks']:
        if not p.get('window'):
            continue
        station = resolve_station(ctx, p)
        if station and station.get('latitude') is not None and station.get('longitude') is not None:
            picks.append({**p, 'station_id': str(station['_id']), 'coords': (station['latitude'], station['longitude'])})
    if not picks:
        print(f"[LocMag] cluster {cluster['_id']}: no pick with a waveform window and station coordinates")
        return None
    arrivals, arrival_source = collect_arrivals(ctx, picks)
    tier = ctx['tiers']['locmag']
    started = time.perf_counter()
    # a registered adapter takes (params, picks) and returns the same dict as `locate`
    result = (adapter('locmag', tier) or (lambda pr, pk: locate(pr, pk, tier)))(params, picks)
    latency_ms = (time.perf_counter() - started) * 1000
    extra = {k: v for k, v in result.items() if k not in ('longitude', 'latitude', 'depth', 'mag', 'origin_time')}
    missing = unavailable('locmag', tier, extra, 'min_stations' if len(picks) < 2 else 'not_computed')
    meta = execution_meta(ctx, 'locmag', metrics={'stations_used': len(picks)}, unavailable=missing,
                          latency_ms=latency_ms)
    magnitude = {'type': 'Mw', 'value': round(result['mag'], 2), 'modified_by': None}
    if 'mag_uncertainty' in result:
        magnitude['uncertainty'] = result['mag_uncertainty']
    magnitude_id = magnitude_col.insert_one({**magnitude, 'created_at': UTCDateTime().now().datetime,
                                             **result_fields(ctx)}).inserted_id
    event = {
        'cluster': {'_id': cluster['_id'], 'pick_ids': [p['_id'] for p in picks],
                    'network': picks[0]['network'], 'station': picks[0]['station'],
                    'timestamp': picks[0]['timestamp'], 'origin_time': str(result['origin_time'])},
        'arrivals': arrivals,
        'arrival_source': arrival_source,
        'longitude': round(result['longitude'], 6),
        'latitude': round(result['latitude'], 6),
        'depth': round(result['depth'], 3),
        **extra,
        'modified_by': None,
    }
    if -180 <= event['longitude'] <= 180 and -90 <= event['latitude'] <= 90:
        event['region'] = FlinnEngdahl().get_region(event['longitude'], event['latitude'])
    db_event = {
        'name': "Earthquake " + str(result['origin_time']),
        **event,
        'cluster': ObjectId(cluster['_id']),
        'origin_time': result['origin_time'].datetime,
        'arrival_ids': [ObjectId(a['_id']) for a in arrivals if a.get('arrival_source') != 'p_pick'],
        'magnitude_ids': [magnitude_id],
        'created_at': UTCDateTime().now().datetime,
        **result_fields(ctx),
        'execution_meta': meta,
    }
    event_id = event_col.insert_one(db_event).inserted_id
    message = {**event, '_id': str(event_id), 'magnitudes': [{**magnitude, '_id': str(magnitude_id)}],
               'pipeline_ctx': ctx, 'execution_meta': meta}
    producer.send(EVENT_TOPIC, json.dumps(message, default=str).encode())
    print(f"[LocMag] lane {ctx['lane_id']}: event {event_id} M{magnitude['value']}")
    return message


def process_cluster(message):
    for cluster in json.loads(message.value.decode('utf-8')):
        try:
            process_cluster_data(cluster)
        except Exception as e:
            print("Error locmag:", e)
            traceback.print_exc()


if __name__ == "__main__":
    from concurrent.futures import ThreadPoolExecutor

    print("Processing locmag")
    # clusters wait for Phase Arrival, so several run side by side
    with ThreadPoolExecutor(max_workers=5) as executor:
        for message in cluster_consumer:
            executor.submit(process_cluster, message)
