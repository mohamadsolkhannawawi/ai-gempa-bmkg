import os
os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['MPLBACKEND'] = 'Agg'

import json
import math
import time
import traceback

import numpy as np
import pymongo
import redis
from bson import ObjectId
from dotenv import load_dotenv
from kafka import KafkaConsumer, KafkaProducer
from obspy import UTCDateTime
from sklearn.cluster import DBSCAN

from seisra_pipeline.context import enabled, redis_key, result_fields, stage_params
from seisra_pipeline.meta import execution_meta
from seisra_pipeline.profiles import unavailable
from seisra_pipeline.registry import adapter

# Association per tier (DESIGN §5.2): low turns each pick into a one-station cluster (the
# previous behaviour); medium groups picks of nearby stations inside a time window; high runs
# DBSCAN on origin-time estimates (pick time minus distance / Vp) and reports azimuth gap and
# the spread of those estimates; extra_high adds `association_score`, the share of the cluster's
# picks whose origin estimate lies within eps of the cluster origin.

load_dotenv("./.env")
KAFKA_HOST = os.getenv("kafka_host")
KAFKA_PORT = os.getenv("kafka_port")
REDIS_HOST = os.getenv("redis_host")
REDIS_PORT = os.getenv("redis_port")
MONGO_HOST = os.getenv("database_host")
MONGO_PORT = os.getenv("database_port")
DB_NAME = os.getenv("database_name")
PICK_TOPIC = os.getenv("pick_topic")
CLUSTER_TOPIC = os.getenv("cluster_topic")

ORIGIN_OFFSET_SEC = 10  # one-station clusters keep the old origin estimate: pick time - 10 s
EARTH_RADIUS_KM = 6371.0
PENDING_TTL_SEC = 900  # same as the runner's RUNNER_SETTLE_MAX_SEC default

redis_client = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=0)
pick_consumer = KafkaConsumer(
    PICK_TOPIC,
    bootstrap_servers=[f"{KAFKA_HOST}:{KAFKA_PORT}"],
    group_id=os.getenv("association_group", "seisra-association"),
)
producer = KafkaProducer(bootstrap_servers=[f"{KAFKA_HOST}:{KAFKA_PORT}"])
mongodb_client = pymongo.MongoClient(host=MONGO_HOST, port=int(MONGO_PORT), directConnection=True)
db = mongodb_client[DB_NAME]
cluster_col = db['cluster']
_stations = {}


def station_coords(network, code):
    key = (network, code)
    if key not in _stations:
        doc = db['station'].find_one({'network': network, 'code': code}, {'latitude': 1, 'longitude': 1})
        _stations[key] = (doc['latitude'], doc['longitude']) if doc and doc.get('latitude') is not None else None
    return _stations[key]


def distance_km(a, b):
    lat1, lon1, lat2, lon2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(h))


def azimuth(origin, target):
    lat1, lon1, lat2, lon2 = map(math.radians, (origin[0], origin[1], target[0], target[1]))
    x = math.sin(lon2 - lon1) * math.cos(lat2)
    y = math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(lon2 - lon1)
    return (math.degrees(math.atan2(x, y)) + 360) % 360


def azimuth_gap(centre, coords):
    angles = sorted(azimuth(centre, c) for c in coords)
    if len(angles) < 2:
        return 360.0
    gaps = [b - a for a, b in zip(angles, angles[1:])] + [360 - angles[-1] + angles[0]]
    return round(max(gaps), 1)


def emit(ctx, picks, origin_time, fields, latency_ms=None):
    """Store a cluster and send it to LocMag. `picks` carry their station coords and waveform window."""
    station_ids = sorted({p['station_id'] for p in picks})
    missing = unavailable("association", ctx["tiers"]["association"], fields, "not_computed")
    meta = execution_meta(ctx, "association", metrics={"clusters_formed": 1, "picks_associated": len(picks)},
                          unavailable=missing, latency_ms=latency_ms)
    doc = {
        'pick_ids': [ObjectId(p['_id']) for p in picks],
        'origin_time': origin_time.datetime,
        'rank': 1,
        'modified_by': None,
        'created_at': UTCDateTime().now().datetime,
        'n_stations': len(station_ids),
        'station_ids': [ObjectId(s) for s in station_ids],
        **fields,
        **result_fields(ctx),
        'execution_meta': meta,
    }
    cluster_id = cluster_col.insert_one(doc).inserted_id
    message = [{
        '_id': str(cluster_id),
        'origin_time': [str(origin_time)],
        'rank': 1,
        'picks': [{k: v for k, v in p.items() if k != 'coords'} for p in picks],
        'modified_by': None,
        'n_stations': len(station_ids),
        **fields,
        'pipeline_ctx': ctx,
    }]
    producer.send(CLUSTER_TOPIC, json.dumps(message, default=str).encode())
    print(f"[association] lane {ctx['lane_id']}: cluster {cluster_id} with {len(station_ids)} station(s)")
    return cluster_id


def first_per_station(picks):
    seen, out = set(), []
    for pick in sorted(picks, key=lambda p: p['t']):
        if pick['station_id'] not in seen:
            seen.add(pick['station_id'])
            out.append(pick)
    return out


def time_window(ctx, params, candidates):
    """Picks of stations near the earliest one, inside `window_sec`."""
    clusters = []
    remaining = sorted(candidates, key=lambda p: p['t'])
    while remaining:
        anchor = remaining[0]
        group = [p for p in remaining
                 if p['t'] - anchor['t'] <= params['window_sec']
                 and distance_km(anchor['coords'], p['coords']) <= params['max_distance_km']]
        group = first_per_station(group)
        if len(group) >= params['min_stations']:
            clusters.append((group, UTCDateTime(anchor['t']) - ORIGIN_OFFSET_SEC, {}))
            used = {p['_id'] for p in group}
            remaining = [p for p in remaining if p['_id'] not in used]
        else:
            remaining = remaining[1:]
    return clusters


def dbscan_traveltime(ctx, params, candidates):
    """DBSCAN over origin-time estimates t_i - d_i / Vp, with d_i from the candidates' centroid."""
    if len(candidates) < params['min_stations']:
        return []
    centre = (float(np.mean([p['coords'][0] for p in candidates])), float(np.mean([p['coords'][1] for p in candidates])))
    candidates = [p for p in candidates if distance_km(centre, p['coords']) <= params['max_distance_km']]
    if len(candidates) < params['min_stations']:
        return []
    origins = np.array([[p['t'] - distance_km(centre, p['coords']) / params['vp_km_s']] for p in candidates])
    labels = DBSCAN(eps=params['eps_sec'], min_samples=params['min_stations']).fit_predict(origins)
    clusters = []
    for label in sorted(set(labels) - {-1}):
        members = [p for p, l in zip(candidates, labels) if l == label]
        group = first_per_station(members)
        if len(group) < params['min_stations']:
            continue
        group_origins = [o[0] for o, l in zip(origins, labels) if l == label]
        group_centre = (float(np.mean([p['coords'][0] for p in group])), float(np.mean([p['coords'][1] for p in group])))
        fields = {
            'azimuth_gap': azimuth_gap(group_centre, [p['coords'] for p in group]),
            'rms_residual': round(float(np.std(group_origins)), 3),
        }
        origin = float(np.median(group_origins))
        if params.get('score'):
            fields['association_score'] = round(sum(abs(o - origin) <= params['eps_sec'] for o in group_origins) / len(group_origins), 3)
        clusters.append((group, UTCDateTime(origin), fields))
    return clusters


ALGORITHMS = {"time_window": time_window, "dbscan_traveltime": dbscan_traveltime}


def consume_pick(data):
    ctx = data.get('pipeline_ctx')
    if not ctx or not enabled(ctx, 'association'):
        return []
    params = stage_params(ctx, 'association')
    coords = station_coords(data['network'], data['station'])
    picks = [{**p, 'station_id': data['station_id'], 'network': data['network'], 'station': data['station'],
              'coords': coords, 't': UTCDateTime(p['timestamp']).timestamp} for p in data['picks']]
    if params['algorithm'] == 'per_pick' or coords is None:
        # one-station clusters; a station without coordinates cannot join a multi-station one
        if params['algorithm'] != 'per_pick':
            return []
        return [emit(ctx, [p], UTCDateTime(p['t']) - ORIGIN_OFFSET_SEC, {}) for p in picks]

    key = redis_key(ctx, 'assoc:picks')
    for pick in picks:
        redis_client.zadd(key, {json.dumps(pick, default=str): pick['t']})
    newest = max(p['t'] for p in picks)
    redis_client.zremrangebyscore(key, '-inf', newest - 2 * params['window_sec'])
    # pruned by data time above; the wall-clock TTL only drops idle lanes. Picks of one event reach
    # this worker minutes apart when the waveform partitions lag differently.
    redis_client.expire(key, PENDING_TTL_SEC)
    members = redis_client.zrangebyscore(key, newest - params['window_sec'], '+inf')
    candidates = [json.loads(m) for m in members]
    for c in candidates:
        c['coords'] = tuple(c['coords'])
    emitted = []
    # a registered adapter takes the same arguments and returns [(picks, origin UTCDateTime, fields)]
    algorithm = adapter('association', ctx['tiers']['association']) or ALGORITHMS[params['algorithm']]
    started = time.perf_counter()
    groups = algorithm(ctx, params, candidates)
    latency_ms = (time.perf_counter() - started) * 1000
    for group, origin, fields in groups:
        emitted.append(emit(ctx, group, origin, fields, latency_ms))
        used = {p['_id'] for p in group}
        for member in members:
            if json.loads(member)['_id'] in used:
                redis_client.zrem(key, member)
    return emitted


if __name__ == "__main__":
    print("Processing association")
    # One message at a time: grouping reads and changes the per-lane pick set
    for message in pick_consumer:
        try:
            consume_pick(json.loads(message.value.decode('utf-8')))
        except Exception as e:
            print("Error association:", e)
            traceback.print_exc()
