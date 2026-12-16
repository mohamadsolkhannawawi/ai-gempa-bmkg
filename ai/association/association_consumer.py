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
# previous behaviour); medium groups picks of nearby stations inside a time window; high grid-
# searches the source point where the origin-time estimates (pick time minus distance / Vp) agree
# best, runs DBSCAN on those estimates and reports azimuth gap and their spread; extra_high adds
# `association_score`, the share of the cluster's picks whose origin estimate lies within eps of
# the cluster origin. Multi-station tiers emit one cluster per event: per-channel picks of a
# station are merged first, and a group whose origin falls within `window_sec` of a cluster this
# lane already emitted is absorbed instead of emitted again.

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
# Source grid search (high/extra_high): the box around the candidates' stations, nodes per axis,
# zoom levels and nodes kept per level; each level zooms to ±1 cell around each kept node, so a
# 14° box goes ~1° -> 0.15° -> 0.02° (at most 225 + 2 x 4 x 225 nodes per search).
GRID_MARGIN_DEG = 2.0
GRID_POINTS = 15
GRID_LEVELS = 3
GRID_BEAM = 4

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
_no_coords_logged = set()
_heartbeat = {}
HEARTBEAT_SEC = 60


def association_params(ctx):
    """Optional per-tier environment values, without mutating the shared profile."""
    values = dict(stage_params(ctx, "association"))
    tier = ctx["tiers"]["association"].upper()
    for key in ("window_sec", "max_distance_km", "min_stations", "merge_sec", "vp_km_s", "eps_sec"):
        name = f"ASSOC_{tier}_{key.upper()}"
        raw = os.getenv(name)
        if key not in values or not raw:
            continue
        value = int(raw) if key == "min_stations" else float(raw)
        if not math.isfinite(value) or value <= 0 or (key == "min_stations" and value < 3):
            raise ValueError(f"Invalid {name}")
        values[key] = value
    if "window_sec" in values:
        reach = values["window_sec"] + (values["max_distance_km"] / values["vp_km_s"] if "vp_km_s" in values else 0)
        if reach >= PENDING_TTL_SEC or values["merge_sec"] > values["window_sec"]:
            raise ValueError(f"Invalid association time bounds for {tier}")
    return values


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


def distance_km(a, b):
    """Great-circle distance; works on scalars and on numpy arrays (broadcast)."""
    lat1, lon1, lat2, lon2 = map(np.radians, (a[0], a[1], b[0], b[1]))
    h = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * EARTH_RADIUS_KM * np.arcsin(np.sqrt(h))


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
    meta['association_params'] = association_params(ctx)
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


def merge_channels(picks, merge_sec):
    """One pick per station arrival: picks (Z/N/E) within `merge_sec` after the station's last kept pick are dropped."""
    last, out = {}, []
    for pick in sorted(picks, key=lambda p: p['t']):
        if pick['t'] - last.get(pick['station_id'], -math.inf) > merge_sec:
            last[pick['station_id']] = pick['t']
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


def window_fit(origins, valid, tol):
    """Per row (grid node): the most valid origin estimates inside one `tol` window, minus their
    spread / tol (< 1) as the tie-break. Vectorised over rows: one search runs ~2000 nodes."""
    rows, n = origins.shape
    o = origins - origins.min()
    span = o.max() + 2 * tol
    # invalid estimates are moved apart so that each sits alone in its window
    o = np.sort(np.where(valid, o, span + 2 * tol * np.arange(n)), axis=1)
    # one searchsorted for all rows: each row is shifted past the end of the previous one
    flat = (o + (np.arange(rows) * (span + 2 * tol * (n + 1)))[:, None]).ravel()
    ends = np.searchsorted(flat, flat + tol, side='right').reshape(rows, n) - n * np.arange(rows)[:, None]
    counts = ends - np.arange(n)
    zero = np.zeros((rows, 1))
    s1 = np.concatenate([zero, o.cumsum(1)], 1)
    s2 = np.concatenate([zero, (o ** 2).cumsum(1)], 1)
    mean = (np.take_along_axis(s1, ends, 1) - s1[:, :n]) / counts
    var = (np.take_along_axis(s2, ends, 1) - s2[:, :n]) / counts - mean ** 2
    return (counts - np.sqrt(np.clip(var, 0, None)) / tol).max(1)


def locate_source(params, candidates):
    """Coarse-to-fine grid search for the point where the origin estimates t - d/Vp agree best.

    Searches the candidates' bounding box + GRID_MARGIN_DEG; stations beyond `max_distance_km` of
    a node do not count there. Returns (lat, lon), or None when no node reaches `min_stations`."""
    lat = np.array([p['coords'][0] for p in candidates])
    lon = np.array([p['coords'][1] for p in candidates])
    lon = lon[0] + (lon - lon[0] + 180) % 360 - 180
    t = np.array([p['t'] for p in candidates])
    centres = [((lat.min() + lat.max()) / 2, (lon.min() + lon.max()) / 2)]
    half = ((lat.max() - lat.min()) / 2 + GRID_MARGIN_DEG, (lon.max() - lon.min()) / 2 + GRID_MARGIN_DEG)
    for _ in range(GRID_LEVELS):
        dlat, dlon = (g.ravel() for g in np.meshgrid(np.linspace(-half[0], half[0], GRID_POINTS),
                                                     np.linspace(-half[1], half[1], GRID_POINTS), indexing='ij'))
        glat = np.concatenate([c[0] + dlat for c in centres])
        glon = np.concatenate([c[1] + dlon for c in centres])
        cell = (2 * half[0] / (GRID_POINTS - 1), 2 * half[1] / (GRID_POINTS - 1))
        # a source between nodes shifts each origin estimate by up to ± half a cell diagonal / Vp
        c = centres[0]
        tol = params['eps_sec'] + distance_km(c, (c[0] + cell[0], c[1] + cell[1])) / params['vp_km_s']
        dist = distance_km((glat[:, None], glon[:, None]), (lat[None, :], lon[None, :]))
        valid = dist <= params['max_distance_km']
        origins = t - dist / params['vp_km_s']
        scores = np.where(valid.sum(1) >= params['min_stations'], window_fit(origins, valid, tol), -math.inf)
        # keep several nodes: with few stations the fit has long valleys, one node can zoom into the wrong one
        best = [i for i in np.argsort(-scores)[:GRID_BEAM] if scores[i] > -math.inf]
        if not best:
            return None
        centres, half = [(float(glat[i]), float(glon[i])) for i in best], cell
    return centres[0]


def dbscan_traveltime(ctx, params, candidates):
    """DBSCAN over origin-time estimates t_i - d_i / Vp, with d_i from the grid-searched source."""
    # Stations observing the same source must lie within two radii of each other.
    # Separate disconnected networks before computing a local source grid.
    coords = list(dict.fromkeys(tuple(p['coords']) for p in candidates))
    if not coords:
        return []
    points = np.array(coords).T
    unvisited = set(range(len(coords)))
    clusters = []
    while unvisited:
        stack = [unvisited.pop()]
        component = set()
        while stack:
            i = stack.pop()
            component.add(coords[i])
            distances = distance_km(coords[i], points)
            neighbours = unvisited.intersection(np.flatnonzero(distances <= 2 * params['max_distance_km']))
            unvisited.difference_update(neighbours)
            stack.extend(neighbours)
        local = [p for p in candidates if tuple(p['coords']) in component]
        if len({p['station_id'] for p in local}) >= params['min_stations']:
            clusters.extend(regional_groups(params, local))
    return clusters


def regional_groups(params, candidates):
    source = locate_source(params, candidates)
    if source is None:
        return []
    near = [p for p in candidates if distance_km(source, p['coords']) <= params['max_distance_km']]
    origins = np.array([[p['t'] - distance_km(source, p['coords']) / params['vp_km_s']] for p in near])
    # DBSCAN sees the estimates relative to the earliest: raw epoch seconds (~1.5e9) lose the
    # sub-second spread to rounding in sklearn's distance (x^2 + y^2 - 2xy) and nothing clusters
    labels = DBSCAN(eps=params['eps_sec'], min_samples=params['min_stations']).fit_predict(origins - origins.min())
    clusters = []
    for label in sorted(set(labels) - {-1}):
        members = [p for p, l in zip(near, labels) if l == label]
        group = first_per_station(members)
        if len(group) < params['min_stations']:
            continue
        group_origins = [o[0] for o, l in zip(origins, labels) if l == label]
        fields = {
            'azimuth_gap': azimuth_gap(source, [p['coords'] for p in group]),
            'rms_residual': round(float(np.std(group_origins)), 3),
        }
        origin = float(np.median(group_origins))
        if params.get('score'):
            fields['association_score'] = round(sum(abs(o - origin) <= params['eps_sec'] for o in group_origins) / len(group_origins), 3)
        fields['_source'] = tuple(map(float, source))
        clusters.append((group, UTCDateTime(origin), fields))
    return clusters


ALGORITHMS = {"time_window": time_window, "dbscan_traveltime": dbscan_traveltime}


def consume_pick(data):
    ctx = data.get('pipeline_ctx')
    if not ctx or not enabled(ctx, 'association'):
        return []
    params = association_params(ctx)
    station = resolve_station(ctx, data)
    if station is None:
        return []
    coords = (station.get('latitude'), station.get('longitude'))
    if None in coords:
        coords = None
    picks = [{**p, 'station_id': str(station['_id']), 'network': data['network'], 'station': data['station'],
              'coords': coords, 't': UTCDateTime(p['timestamp']).timestamp} for p in data['picks']]
    if params['algorithm'] == 'per_pick' or coords is None:
        # one-station clusters; a station without coordinates cannot join a multi-station one
        if params['algorithm'] != 'per_pick':
            if (data['network'], data['station']) not in _no_coords_logged:
                _no_coords_logged.add((data['network'], data['station']))
                print(f"[association] station {data['network']}.{data['station']} has no coordinates: its picks are skipped")
            return []
        return [emit(ctx, [p], UTCDateTime(p['t']) - ORIGIN_OFFSET_SEC, {}) for p in picks]

    key = redis_key(ctx, 'assoc:picks')
    for pick in picks:
        redis_client.zadd(key, {json.dumps(pick, default=str): pick['t']})
    oldest, newest = min(p['t'] for p in picks), max(p['t'] for p in picks)
    # Stations sit on different waveform partitions, so one station's picks can run minutes ahead
    # in data time: prune only beyond the lag we wait for, never by one window (that dropped the
    # first P picks before lagging stations delivered theirs). The wall-clock TTL drops idle lanes.
    redis_client.zremrangebyscore(key, '-inf', newest - PENDING_TTL_SEC)
    redis_client.expire(key, PENDING_TTL_SEC)
    # a group holding the new picks lies within one window on either side of them; travel-time
    # tiers also wait for the moveout across max_distance_km (Palu: TOLI2 to SANI is 65 s, so a
    # 60 s reach from the SANI pick dropped TOLI2 and the event, depending on arrival order)
    reach = params['window_sec'] + (params['max_distance_km'] / params['vp_km_s'] if 'vp_km_s' in params else 0)
    members = redis_client.zrangebyscore(key, oldest - reach, newest + reach)
    candidates = [json.loads(m) for m in members]
    for c in candidates:
        c['coords'] = tuple(c['coords'])
    candidates = merge_channels(candidates, params['merge_sec'])
    emitted = []
    # a registered adapter takes the same arguments and returns [(picks, origin UTCDateTime, fields)]
    algorithm = adapter('association', ctx['tiers']['association']) or ALGORITHMS[params['algorithm']]
    started = time.perf_counter()
    groups = algorithm(ctx, params, candidates)
    latency_ms = (time.perf_counter() - started) * 1000
    # heartbeat (at most once a minute per lane) so the live lane's activity shows in the logs
    if time.time() - _heartbeat.get(ctx['lane_id'], 0) >= HEARTBEAT_SEC:
        _heartbeat[ctx['lane_id']] = time.time()
        print(f"[association] lane {ctx['lane_id']}: {len(candidates)} pick(s) from "
              f"{len({c['station_id'] for c in candidates})} station(s) in the window, {len(groups)} group(s)")
    # origins of the clusters this lane emitted: later groups of the same event are absorbed
    emitted_key = redis_key(ctx, 'assoc:emitted')
    redis_client.zremrangebyscore(emitted_key, '-inf', newest - PENDING_TTL_SEC)
    for group, origin, fields in groups:
        # Simultaneous events on different continents must not suppress one another.
        recent = redis_client.zrangebyscore(emitted_key, origin.timestamp - params['window_sec'],
                                             origin.timestamp + params['window_sec'])
        centre = fields.pop('_source', None)
        if centre is None:
            latitudes, longitudes = np.array([p['coords'] for p in group]).T
            lon = longitudes[0] + (longitudes - longitudes[0] + 180) % 360 - 180
            centre = (float(latitudes.mean()), float(lon.mean()))

        def nearby(member):
            raw = member.decode() if isinstance(member, bytes) else member
            if not raw.startswith('{'):  # legacy entries expire after the pending TTL
                return True
            return distance_km(json.loads(raw)['anchor'], centre) <= 2 * params['max_distance_km']
        if not any(nearby(member) for member in recent):
            cluster_id = emit(ctx, group, origin, fields, latency_ms)
            emitted.append(cluster_id)
            marker = json.dumps({'id': str(cluster_id), 'anchor': centre})
            redis_client.zadd(emitted_key, {marker: origin.timestamp})
            redis_client.expire(emitted_key, PENDING_TTL_SEC)
        used = {p['_id'] for p in group}
        for member in members:
            if json.loads(member)['_id'] in used:
                redis_client.zrem(key, member)
    return emitted


if __name__ == "__main__":
    for tier in ("medium", "high", "extra_high"):
        print("Processing association", tier, association_params({"tiers": {"association": tier}}))
    # One message at a time: grouping reads and changes the per-lane pick set
    for message in pick_consumer:
        try:
            consume_pick(json.loads(message.value.decode('utf-8')))
        except Exception as e:
            print("Error association:", e)
            traceback.print_exc()
