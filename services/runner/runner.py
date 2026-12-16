"""Workbench runner (ARCHITECTURE §4.6, F4.1).

Claims queued runs from `analysis_runs`, reads their waveform (upload, FDSN or the archive for
a snapshot) and publishes it to the waveform topic exactly like the seedlink service does, but
with `pipeline_ctx.source = "sandbox"` and the run id, so the AI workers process it with the
run's own pipeline and their results never mix with live data. Uploaded pick/cluster CSV files
(flow E) are sent straight to the pick/cluster topics with their waveform windows."""
import csv
import json
import os
import time
import traceback
from datetime import datetime, timezone

import numpy as np
from bson import ObjectId
from dotenv import load_dotenv
from kafka import KafkaAdminClient, KafkaProducer, TopicPartition
from obspy import Stream, UTCDateTime, read
from pymongo import MongoClient, ReturnDocument

from seisra_pipeline.context import result_fields
from seisra_pipeline.meta import execution_meta
from seisra_pipeline.profiles import STAGES

load_dotenv("./.env")
WAVEFORM_TOPIC = os.getenv("waveform_topic", "waveform_seedlink")
PICK_TOPIC = os.getenv("pick_topic", "pick")
CLUSTER_TOPIC = os.getenv("cluster_topic", "cluster")
ARRIVAL_WAVEFORM_TOPIC = os.getenv("arrival_waveform_topic", "arrival_waveform")
SPEEDUP = float(os.getenv("RUNNER_SPEEDUP", "10"))  # stream time advanced per wall-clock second
CHUNK_SEC = 5
SETTLE_SEC = int(os.getenv("RUNNER_SETTLE_SEC", "90"))  # wait for the last results before counting them
# The AI workers also serve the live lanes, so a run may queue behind live data: wait (up to this)
# until P-Pick has consumed the run's last waveform and the result counts stop changing
SETTLE_MAX_SEC = int(os.getenv("RUNNER_SETTLE_MAX_SEC", "900"))
QUIET_SEC = 30
P_PICK_GROUP = os.getenv("p_pick_consumer_group", "seisra-p-pick-consumer")
ARCHIVE = os.getenv("ARCHIVE_DIR", "/archive")
FDSN_LOCAL = os.getenv("FDSN_LOCAL_URL", "http://fdsn-api:8002")
# ObsPy 1.4.0 predates the EarthScope alias. Keep these catalog roots in sync
# with the API station probe. GFZ still works through ObsPy's built-in mapping.
FDSN_CATALOG_URLS = {
    "EARTHSCOPE": "https://service.earthscope.org",
    "AUSPASS": "http://auspass.edu.au",
}
SAMPLE_RATE = 20
WINDOW = 160
BEFORE_SEC = 5
CHANNEL_PREFIXES = ("BH", "HH", "SH")

db = MongoClient(host=os.getenv("database_host"), port=int(os.getenv("database_port", "27017")))[os.getenv("database_name")]
producer = None


def fdsn_base(value):
    """FDSN server of a station: a full URL, an ObsPy short name (GFZ, IRIS, ...) as the seeded
    catalog stores it, or a bare host:port, which gets http://."""
    value = (value or "").strip()
    if not value:
        return None
    if value.upper() in FDSN_CATALOG_URLS:
        return FDSN_CATALOG_URLS[value.upper()]
    if "://" in value or value.replace("-", "").replace("_", "").isalnum():
        return value
    return f"http://{value}"


def now():
    return datetime.now(timezone.utc)


def context(run) -> dict:
    spec = run["spec"]
    return {
        "lane_id": run["run_id"],
        "org_ids": [str(run["org_id"])],
        "run_id": run["run_id"],
        "source": "sandbox",
        "profile_version": None,
        "mode": "custom",
        "preset": None,
        "stages": [s for s in STAGES if spec.get(s, {}).get("enabled")],
        "tiers": {s: e["tier"] for s, e in spec.items() if e.get("enabled")},
        "tier_status": run.get("tier_status", {}),
        "weight": run.get("weight"),
        "billing_weight": run.get("billing_weight"),
        "degraded": None,
    }


# ------------------------------------------------------------------ sources


def fdsn_instruments(stream):
    """Keep one location and band per station for the component-keyed AI buffers."""
    stream.merge(method=-1)  # keep missing samples as gaps
    stations = {}
    for trace in stream:
        s = trace.stats
        if s.npts < 2 or s.channel[-1:] not in ("Z", "N", "E", "1", "2"):
            continue
        groups = stations.setdefault((s.network, s.station), {})
        groups.setdefault((s.location, s.channel[:2]), []).append(trace)

    def rank(item):
        (location, band), traces = item
        seconds = {}
        for trace in traces:
            component = trace.stats.channel[-1]
            seconds[component] = seconds.get(component, 0) + (trace.stats.endtime - trace.stats.starttime)
        # Prefer a full ZNE set, then the longest coverage. Never rename 1/2 to N/E.
        complete = all(c in seconds for c in "ZNE")
        duration = min(seconds[c] for c in "ZNE") if complete else seconds.get("Z", 0)
        return (not complete, "Z" not in seconds, -duration, CHANNEL_PREFIXES.index(band), location)

    selected = Stream()
    for groups in stations.values():
        _, traces = min(groups.items(), key=rank)
        selected += Stream(traces)
    return selected


def load_stream(run) -> Stream:
    inputs = run["inputs"]
    if run["source_type"] == "upload":
        stream = Stream()
        for name in sorted(os.listdir(inputs["dir"])):
            if name.lower().endswith((".mseed", ".miniseed", ".sac")):
                stream += read(os.path.join(inputs["dir"], name))
        upsert_uploaded_stations(run)
    elif run["source_type"] == "fdsn":
        from obspy.clients.fdsn import Client
        from obspy.clients.fdsn.header import FDSNNoDataException

        stream = Stream()
        start, end = UTCDateTime(inputs["start"]), UTCDateTime(inputs["end"])
        for station in inputs["stations"]:
            url = fdsn_base(FDSN_LOCAL if inputs.get("server", "local") == "local" else station.get("server_fdsn"))
            if not url:
                continue
            client = Client(url, timeout=30)
            try:
                stream += client.get_waveforms(station["network"], station["code"], "*", "?H?", start, end)
            except FDSNNoDataException:
                # Availability differs per station. Other service errors must still fail the run.
                continue
    else:  # snapshot: the last N archived minutes from the SDS archive written by the archiver
        from obspy.clients.filesystem.sds import Client

        archive = Client(ARCHIVE)
        archive.FMTSTR = ARCHIVER_FMTSTR
        minutes = int(inputs["minutes"])
        end = UTCDateTime()
        stream = Stream()
        for station in inputs["stations"]:
            stream += archive.get_waveforms(station["network"], station["code"], "*", "?H?",
                                            end - 60 * (minutes + SNAPSHOT_LOOKBACK_MIN), end)
        stream = Stream([t for t in stream if t.stats.channel.upper().startswith(CHANNEL_PREFIXES)])
        window = snapshot_window(stream, minutes, as_of=end)
        if window:
            db.analysis_runs.update_one({"_id": run["_id"]}, {"$set": {"progress.window": window}})
        return stream
    stream = Stream([t for t in stream if t.stats.channel.upper().startswith(CHANNEL_PREFIXES)])
    if run["source_type"] == "fdsn":
        stream = fdsn_instruments(stream)
        if not stream:
            raise ValueError("Tidak ada data FDSN BH*/HH*/SH* untuk stasiun dan rentang waktu yang dipilih.")
        return stream
    stream.merge(method=1, fill_value="interpolate")
    return stream


# File layout of services/archiver (archiving_app_replica.py): SDS folders, but the file name ends in
# ".mseed" and the day of year is not zero-padded, so ObsPy's default SDS pattern finds nothing.
ARCHIVER_FMTSTR = ("{year}/{network}/{station}/{channel}.{sds_type}/"
                   "{network}.{station}.{location}.{channel}.{sds_type}.{year}.{doy}.mseed")


# The archiver writes the SDS files every ARCHIVE_INTERVAL_SEC (5 minutes by default), so the newest
# minutes are not on disk yet: a snapshot looks back this far and ends at the newest archived sample.
SNAPSHOT_LOOKBACK_MIN = 30


def snapshot_window(stream, minutes, *, as_of=None):
    """Trim `stream` in place to the `minutes` before its newest sample; returns the window
    ({start, end} ISO strings) or None for an empty stream."""
    if as_of is not None:
        stream.trim(endtime=as_of, nearest_sample=False)
    if len(stream) == 0:
        return None
    end = max(tr.stats.endtime for tr in stream)
    if as_of is not None and as_of - end > 60 * SNAPSHOT_LOOKBACK_MIN:
        raise ValueError(f"Data arsip terakhir lebih lama dari {SNAPSHOT_LOOKBACK_MIN} menit.")
    start = end - 60 * minutes
    stream.trim(start, end)
    for trace in [tr for tr in stream if tr.stats.npts == 0]:
        stream.remove(trace)
    # Leave missing intervals empty. Interpolation across an outage would synthesize
    # observations in a snapshot of the live archive.
    stream.merge(method=-1)
    return {"start": str(start), "end": str(end)}


def upsert_uploaded_stations(run):
    """stations.csv in an upload adds stations owned by the organization (not enabled for live)."""
    path = os.path.join(run["inputs"]["dir"], "stations.csv")
    if not os.path.isfile(path):
        return
    with open(path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            network, code = row.get("network", "").strip(), row.get("code", "").strip()
            if not network or not code:
                continue
            try:
                lat, lon = float(row["latitude"]), float(row["longitude"])
            except (KeyError, ValueError):
                continue
            db.station.update_one(
                {"network": network, "code": code, "owner_org_id": run["org_id"]},
                {"$setOnInsert": {"name": row.get("name") or code, "latitude": lat, "longitude": lon,
                                  "elevation": float(row.get("elevation") or 0), "channel": [],
                                  "owner_org_id": run["org_id"], "status": "enabled", "created_at": now()}},
                upsert=True,
            )


# ------------------------------------------------------------------ publishing


def chunks(stream):
    """(starttime, message) for every CHUNK_SEC piece of every trace, in time order."""
    out = []
    for trace in stream:
        step = int(CHUNK_SEC * trace.stats.sampling_rate)
        data = np.asarray(trace.data, dtype=float)
        # Inclusive FDSN endpoints can leave one sample. ObsPy cannot resample
        # it alone, so retain it in the preceding message.
        for i in range(0, len(data) - 1, step):
            end = i + step
            piece = data[i:end + 1 if end == len(data) - 1 else end]
            start = trace.stats.starttime + i * trace.stats.delta
            out.append((start.timestamp, {
                "starttime": str(start),
                "endtime": str(start + (len(piece) - 1) * trace.stats.delta),
                "sampling_rate": trace.stats.sampling_rate,
                "delta": trace.stats.delta,
                "npts": len(piece),
                "network": trace.stats.network,
                "station": trace.stats.station,
                "location": trace.stats.location or "",
                "channel": trace.stats.channel,
                "waveform": piece.tolist(),
            }))
    return sorted(out, key=lambda item: item[0])


def window_for(stream, network, code, pick_time):
    """8 s window from 5 s before the pick, per component at 20 Hz (what LocMag expects)."""
    window = {}
    t0 = UTCDateTime(pick_time) - BEFORE_SEC
    for trace in stream.select(network=network, station=code):
        tr = trace.copy()
        if tr.stats.sampling_rate != SAMPLE_RATE:
            tr.interpolate(SAMPLE_RATE)
        tr.trim(t0, t0 + (WINDOW - 1) / SAMPLE_RATE, pad=True, fill_value=0)
        if tr.stats.npts >= WINDOW:
            window[tr.stats.channel[-1]] = tr.data[:WINDOW].astype(float).tolist()
    return window


def station_doc(network, code, org_id):
    key = {"network": network, "code": code}
    return (db.station.find_one({**key, "owner_org_id": org_id})
            or db.station.find_one({**key, "owner_org_id": None}))


def external_picks(run, ctx, stream, pick_ids=None):
    """Flow E: picks from picks.csv become pick messages (and Phase Arrival requests)."""
    path = os.path.join(run["inputs"].get("dir", ""), "picks.csv")
    if run["spec"]["p_pick"].get("enabled") or not os.path.isfile(path):
        return []
    if pick_ids is None:
        pick_ids = {}
    events = []
    with open(path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if (row.get("phase") or "P").upper() != "P":
                continue
            station = station_doc(row["network"], row["station"], run["org_id"])
            if station is None:
                continue
            when = UTCDateTime(row["time_utc"])
            key = (station["_id"], when.ns)
            if key in pick_ids:
                continue
            pick = {"timestamp": str(when), "external": True,
                    "window": window_for(stream, row["network"], row["station"], when), "window_start": str(when - BEFORE_SEC)}
            if row.get("uncertainty_s"):
                pick["uncertainty_sec"] = float(row["uncertainty_s"])
            pick_id = db.pick.insert_one({"station_id": station["_id"], "timestamp": when.datetime,
                                          "created_at": now(), "external": True, **result_fields(ctx),
                                          "execution_meta": execution_meta(ctx, "p_pick")}).inserted_id
            pick_ids[key] = pick_id
            message = {"station_id": str(station["_id"]), "network": station["network"], "station": station["code"],
                       "picks": [{"_id": str(pick_id), **pick}], "pipeline_ctx": ctx}
            # send once the stream has passed the pick, so the station buffer holds the window
            events.append((when.timestamp + 30, PICK_TOPIC, message))
            if "phase_arrival" in ctx["stages"]:
                events.append((when.timestamp + 30, ARRIVAL_WAVEFORM_TOPIC, {
                    "type": "pick", "scope": run["run_id"], "pick_id": str(pick_id), "station_id": str(station["_id"]),
                    "network": station["network"], "station": station["code"], "timestamp": str(when), "pipeline_ctx": ctx}))
    return events


def external_clusters(run, ctx, stream, pick_ids=None):
    """Flow E: clusters.csv rows grouped by cluster_id go straight to LocMag."""
    path = os.path.join(run["inputs"].get("dir", ""), "clusters.csv")
    if run["spec"]["association"].get("enabled") or not os.path.isfile(path):
        return []
    if pick_ids is None:
        pick_ids = {}
    groups = {}
    with open(path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            groups.setdefault(row["cluster_id"], []).append(row)
    events = []
    for rows in groups.values():
        picks = []
        seen = set()
        for row in rows:
            station = station_doc(row["network"], row["station"], run["org_id"])
            if station is None or (row.get("phase") or "P").upper() != "P":
                continue
            when = UTCDateTime(row["time_utc"])
            key = (station["_id"], when.ns)
            if key in seen:
                continue
            seen.add(key)
            if key not in pick_ids:
                pick_ids[key] = db.pick.insert_one({"station_id": station["_id"], "timestamp": when.datetime,
                                                    "created_at": now(), "external": True, **result_fields(ctx),
                                                    "execution_meta": execution_meta(ctx, "p_pick")}).inserted_id
            pick_id = pick_ids[key]
            picks.append({"_id": str(pick_id), "station_id": str(station["_id"]), "network": station["network"],
                          "station": station["code"], "timestamp": str(when),
                          "window": window_for(stream, station["network"], station["code"], when)})
        if not picks:
            continue
        first = min(UTCDateTime(p["timestamp"]) for p in picks)
        n_stations = len({p["station_id"] for p in picks})
        cluster_id = db.cluster.insert_one({"pick_ids": [ObjectId(p["_id"]) for p in picks], "origin_time": (first - 10).datetime,
                                            "created_at": now(), "external": True, "n_stations": n_stations,
                                            **result_fields(ctx), "execution_meta": execution_meta(ctx, "association")}).inserted_id
        message = [{"_id": str(cluster_id), "origin_time": [str(first - 10)], "rank": 1, "picks": picks,
                    "modified_by": None, "n_stations": n_stations, "pipeline_ctx": ctx}]
        events.append((first.timestamp + 30, CLUSTER_TOPIC, message))
    return events


def publish(run, stream):
    ctx = context(run)
    timeline = [(t, WAVEFORM_TOPIC, {**m, "pipeline_ctx": ctx}) for t, m in chunks(stream)]
    selected = {(s["network"], s["code"]): s["station_id"]
                for s in run["inputs"].get("stations", []) if s.get("station_id")}
    for _, _, message in timeline:
        key = message["network"], message["station"]
        if key in selected:
            message["station_id"] = str(selected[key])
    # A station and UTC instant identify one external P pick within this run only.
    pick_ids = {}
    timeline += external_picks(run, ctx, stream, pick_ids)
    timeline += external_clusters(run, ctx, stream, pick_ids)
    timeline.sort(key=lambda item: item[0])
    if not timeline:
        return None
    t_first, wall_first = timeline[0][0], time.monotonic()
    last_sent = {}  # station key -> send future of its last waveform message
    for i, (t, topic, message) in enumerate(timeline):
        wait = (t - t_first) / SPEEDUP - (time.monotonic() - wall_first)
        if wait > 0:
            time.sleep(wait)
        # keyed by station like seedlink: one partition per station keeps its chunks in order
        key = f"{message['network']}.{message['station']}".encode() if topic == WAVEFORM_TOPIC else None
        sent = producer.send(topic, json.dumps(message, default=str).encode(), key=key)
        if key:
            last_sent[key] = sent
        if i % 200 == 0:
            db.analysis_runs.update_one({"_id": run["_id"]}, {"$set": {"progress.published": round(100 * i / len(timeline))}})
    producer.flush()
    last = {}  # partition -> offset of the run's last waveform message there
    for future in last_sent.values():
        meta = future.get(timeout=30)
        last[meta.partition] = max(meta.offset, last.get(meta.partition, -1))
    return last or None


def empty_reasons(spec, counts, n_stations):
    """Why an enabled stage produced nothing, for the result page (PRD D10: no made-up output)."""
    on = lambda stage: (spec.get(stage) or {}).get("enabled")  # noqa: E731
    reasons = {}
    if on("p_pick") and not counts["pick"]:
        reasons["p_pick"] = "no_pick"
    if on("phase_arrival") and not counts["arrival"]:
        reasons["phase_arrival"] = "no_pick" if not counts["pick"] else "no_arrival"
    if on("association") and not counts["cluster"]:
        multi = spec["association"].get("tier") != "low"
        reasons["association"] = ("no_pick" if not counts["pick"]
                                  else "min_stations" if multi and n_stations < 3 else "no_cluster")
    if on("locmag") and not counts["event"]:
        reasons["locmag"] = reasons.get("association") or "no_event"
    return reasons


def result_counts(run_id):
    return {name: db[name].count_documents({"run_id": run_id}) for name in ("pick", "arrival", "cluster", "event")}


def group_offsets(admin, group):
    """{TopicPartition: OffsetAndMetadata} on kafka-python 2.x (list_consumer_group_offsets) and
    3.x (list_group_offsets, keyed by group). Without it the run was marked done before the
    slower tiers had finished, so their results were missing."""
    if hasattr(admin, "list_consumer_group_offsets"):
        return admin.list_consumer_group_offsets(group)
    return admin.list_group_offsets(group)[group]


def consumed(last) -> bool:
    """Has the P-Pick consumer group committed past the run's last waveform message on every partition?"""
    admin = KafkaAdminClient(bootstrap_servers=f"{os.getenv('kafka_host')}:{os.getenv('kafka_port')}")
    try:
        offsets = group_offsets(admin, P_PICK_GROUP)
    finally:
        admin.close()
    committed = {tp.partition: meta.offset for tp, meta in offsets.items() if tp.topic == WAVEFORM_TOPIC}
    return all(committed.get(partition, -1) > offset for partition, offset in last.items())


def wait_for_results(run_id, last):
    deadline = time.monotonic() + SETTLE_MAX_SEC
    while last and time.monotonic() < deadline:
        try:
            if consumed(last):
                break
        except Exception as exc:  # admin API unavailable: fall back to the timing rules below
            print(f"[runner] consumer offset check failed: {exc}")
            break
        time.sleep(5)
    time.sleep(SETTLE_SEC)  # downstream stages (arrival, association, locmag) finish after P-Pick
    last = result_counts(run_id)
    while time.monotonic() < deadline:
        time.sleep(QUIET_SEC)
        current = result_counts(run_id)
        if current == last:
            return
        last = current


def processed_station_hours(stream) -> float:
    """Station-hours of waveform really present: the longest channel of each station, without gaps."""
    stations = {}
    for trace in stream:
        seconds = stations.setdefault((trace.stats.network, trace.stats.station), {})
        seconds[trace.id] = seconds.get(trace.id, 0) + trace.stats.npts * trace.stats.delta
    return round(sum(max(c.values()) for c in stations.values()) / 3600, 4)


def finish(run, n_stations, station_hours):
    counts = result_counts(run["run_id"])
    db.analysis_runs.update_one(
        {"_id": run["_id"]},
        {"$set": {"status": "done", "finished_at": now(), "progress.published": 100, "progress.counts": counts,
                  "progress.empty": empty_reasons(run.get("spec") or {}, counts, n_stations),
                  # the jobs service returns the credits reserved for waveform that did not exist
                  "processed_station_hours": station_hours, "credits_charged": run["credits_reserved"]}},
    )


def save_input(run, stream):
    """Keep the run's waveform at 20 Hz for the result page (GET /runs/{id}/waveform)."""
    folder = os.path.join(ARCHIVE, "runs", run["run_id"])
    os.makedirs(folder, exist_ok=True)
    copy = stream.copy()
    for trace in copy:
        if trace.stats.sampling_rate != SAMPLE_RATE:
            trace.interpolate(SAMPLE_RATE)
        trace.data = trace.data.astype(np.float32)
    copy.write(os.path.join(folder, "input.mseed"), format="MSEED")


def process(run):
    try:
        stream = load_stream(run)
        if len(stream) == 0:
            raise ValueError("no waveform data for the requested stations and time")
        db.analysis_runs.update_one({"_id": run["_id"]}, {"$set": {"progress.traces": len(stream)}})
        station_hours = processed_station_hours(stream)
        save_input(run, stream)
        wait_for_results(run["run_id"], publish(run, stream))
        finish(run, len({(tr.stats.network, tr.stats.station) for tr in stream}), station_hours)
        print(f"[runner] {run['run_id']} done")
    except Exception as exc:
        traceback.print_exc()
        # the jobs service gives the reserved credits back for failed runs
        db.analysis_runs.update_one({"_id": run["_id"]},
                                    {"$set": {"status": "failed", "error": str(exc)[:300], "finished_at": now()}})


def claim():
    return db.analysis_runs.find_one_and_update(
        {"status": "queued"}, {"$set": {"status": "running", "started_at": now()}},
        sort=[("created_at", 1)], return_document=ReturnDocument.AFTER,
    )


if __name__ == "__main__":
    producer = KafkaProducer(bootstrap_servers=f"{os.getenv('kafka_host')}:{os.getenv('kafka_port')}",
                             max_request_size=10 * 1024 * 1024)
    print("[runner] waiting for runs")
    while True:
        run = claim()
        if run is None:
            time.sleep(2)
            continue
        process(run)
