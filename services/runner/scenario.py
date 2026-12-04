"""Scenario output for Workbench runs (PRD D9).

Until every tier has its own model, a run must still show output for each stage it enabled.
After the AI workers settle, every enabled stage that stored nothing for the run is filled from
the run's own waveform and station coordinates: picks at the STA/LTA peak of each station,
arrivals from those picks, one cluster, and an event near the earliest stations. The tier's
configured fields come from `simulation` in shared/tier-profiles.json. Every document carries
`execution_meta.scenario = true`, so the UI labels it. Never used for live data."""
import math

import numpy as np
from obspy import UTCDateTime
from obspy.signal.trigger import classic_sta_lta

from seisra_pipeline.context import result_fields
from seisra_pipeline.meta import execution_meta
from seisra_pipeline.profiles import profiles
from seisra_pipeline.registry import rng_for, simulate

DEG_KM = 111.19


def _distance_km(a, b):
    lat = math.radians((a[0] + b[0]) / 2)
    return math.hypot((a[0] - b[0]) * DEG_KM, (a[1] - b[1]) * DEG_KM * math.cos(lat))


def _azimuth_gap(centre, coords):
    angles = sorted((math.degrees(math.atan2((c[1] - centre[1]) * math.cos(math.radians(centre[0])), c[0] - centre[0])) + 360) % 360
                    for c in coords)
    if len(angles) < 2:
        return 360.0
    return round(max([b - a for a, b in zip(angles, angles[1:])] + [360 - angles[-1] + angles[0]]), 1)


def _peak_time(trace):
    """Time of the STA/LTA maximum (1 s / 10 s), or the middle of a trace too short for it."""
    df = trace.stats.sampling_rate
    data = np.asarray(trace.data, dtype=float)
    if len(data) > int(12 * df):
        ratio = classic_sta_lta(data - data.mean(), int(1 * df), int(10 * df))
        return trace.stats.starttime + int(np.argmax(ratio)) / df
    return trace.stats.starttime + len(data) / df / 2


def _meta(ctx, stage, simulated, **metrics):
    return execution_meta(ctx, stage, metrics=metrics or None, simulated=simulated, scenario=True)


def fill(db, run, ctx, stream, station_doc):
    """Fill empty enabled stages for the run. Returns {collection: documents added}."""
    stages, run_id, tiers = ctx["stages"], run["run_id"], ctx["tiers"]
    scope = {"run_id": run_id, "source": "sandbox"}
    added = {}

    stations = []  # (station doc, traces) with coordinates, in stream order
    for net, code in dict.fromkeys((t.stats.network, t.stats.station) for t in stream):
        doc = station_doc(net, code, run["org_id"])
        if doc and doc.get("latitude") is not None:
            stations.append((doc, stream.select(network=net, station=code)))
    if not stations:
        return added

    # ---- P-Pick
    picks = list(db.pick.find(scope))
    if "p_pick" in stages and not picks:
        for doc, traces in stations:
            z = traces.select(component="Z") or traces
            when = _peak_time(z[0])
            fields = {"channel": z[0].stats.channel}
            simulated = simulate(ctx, "p_pick", fields, f"{doc['_id']}|{when}")
            db.pick.insert_one({"station_id": doc["_id"], "timestamp": when.datetime, "created_at": UTCDateTime().datetime,
                                **fields, **result_fields(ctx), "scenario": True,
                                "execution_meta": _meta(ctx, "p_pick", simulated, picks_detected=1)})
        picks = list(db.pick.find(scope))
        added["pick"] = len(picks)
    if not picks:
        return added
    by_station = {str(d["_id"]): (d, tr) for d, tr in stations}
    picks = [p for p in picks if str(p["station_id"]) in by_station]
    picks.sort(key=lambda p: p["timestamp"])
    coords = [(by_station[str(p["station_id"])][0]["latitude"], by_station[str(p["station_id"])][0]["longitude"]) for p in picks]
    # epicentre: weighted toward the earliest stations
    w = np.array([1.0 / (i + 1) for i in range(len(picks))])
    centre = (float(np.dot(w, [c[0] for c in coords]) / w.sum()), float(np.dot(w, [c[1] for c in coords]) / w.sum()))
    cfg = profiles().get("scenario", {})
    vp, vs = cfg.get("vp_km_s", 6.0), cfg.get("vs_km_s", 3.5)

    # ---- Phase Arrival
    arrivals = list(db.arrival.find(scope))
    if "phase_arrival" in stages and not arrivals:
        p_only = profiles()["params"]["phase_arrival"][tiers["phase_arrival"]]["algorithm"] == "p_only"
        for pick, c in zip(picks, coords):
            p_time = UTCDateTime(pick["timestamp"])
            rows = [("P", p_time, {"p_source": "p_pick"})]
            traces = by_station[str(pick["station_id"])][1]
            if not p_only and traces.select(component="N") and traces.select(component="E"):
                d = max(_distance_km(centre, c), 5.0)
                sp = max(d / vs - d / vp, 1.0)
                s_fields = {"sp_interval": round(sp, 3)} if tiers["phase_arrival"] in ("high", "extra_high") else {}
                rows.append(("S", p_time + sp, s_fields))
            for phase, when, fields in rows:
                simulated = simulate(ctx, "phase_arrival", fields, str(pick["_id"]), part=phase)
                db.arrival.insert_one({"pick_source_id": pick["_id"], "station_id": pick["station_id"], "timestamp": when.datetime,
                                       "phase_type": phase, "modified_by": None, "created_at": UTCDateTime().datetime, **fields,
                                       **result_fields(ctx), "scenario": True,
                                       "execution_meta": _meta(ctx, "phase_arrival", simulated)})
        arrivals = list(db.arrival.find(scope))
        added["arrival"] = len(arrivals)

    # ---- Association
    clusters = list(db.cluster.find(scope))
    if "association" in stages and not clusters:
        first = UTCDateTime(picks[0]["timestamp"])
        d0 = _distance_km(centre, coords[0])
        origin = first - d0 / vp
        groups = [[p] for p in picks] if tiers["association"] == "low" else [picks]
        for group in groups:
            group_coords = [(by_station[str(p["station_id"])][0]["latitude"], by_station[str(p["station_id"])][0]["longitude"]) for p in group]
            fields = {}
            if len(group) > 1 and tiers["association"] in ("high", "extra_high"):
                fields["azimuth_gap"] = _azimuth_gap(centre, group_coords)
            simulated = simulate(ctx, "association", fields, "|".join(str(p["_id"]) for p in group)) if len(group) > 1 else []
            db.cluster.insert_one({"pick_ids": [p["_id"] for p in group], "origin_time": (origin if len(group) > 1 else UTCDateTime(group[0]["timestamp"]) - 10).datetime,
                                   "rank": 1, "modified_by": None, "created_at": UTCDateTime().datetime,
                                   "n_stations": len({str(p["station_id"]) for p in group}),
                                   "station_ids": list({p["station_id"] for p in group}), **fields, **result_fields(ctx),
                                   "scenario": True, "execution_meta": _meta(ctx, "association", simulated, picks_associated=len(group))})
        clusters = list(db.cluster.find(scope))
        added["cluster"] = len(clusters)

    # ---- LocMag
    if "locmag" in stages and not db.event.count_documents(scope) and clusters:
        tier = tiers["locmag"]
        for cluster in clusters[: 1 if tiers.get("association") == "low" else len(clusters)]:
            rng = rng_for(run_id, "locmag", tier, cluster["_id"])
            mag_range = cfg.get("magnitude", {}).get(tier, [3.5, 4.5])
            mag = round(rng.uniform(*mag_range), 2)
            extra = {}
            if tier == "low":
                depth, extra["depth_fixed"] = float(profiles()["params"]["locmag"]["low"]["fixed_depth_km"]), True
            else:
                depth = round(rng.uniform(*cfg.get("depth_km", [8, 40])), 3)
                members = [p for p in picks if p["_id"] in set(cluster["pick_ids"])]
                extra["station_magnitude"] = [
                    {"station": by_station[str(p["station_id"])][0]["code"], "value": round(mag + rng.uniform(-0.3, 0.3), 2)}
                    for p in (members if tier != "medium" else members[:1])]
            simulated = simulate(ctx, "locmag", extra, cluster["_id"])
            magnitude = {"type": "Mw", "value": mag, "modified_by": None}
            if "mag_uncertainty" in extra:
                magnitude["uncertainty"] = extra["mag_uncertainty"]
            magnitude_id = db.magnitude.insert_one({**magnitude, "created_at": UTCDateTime().datetime, **result_fields(ctx)}).inserted_id
            jitter = (rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05))
            origin_time = UTCDateTime(cluster["origin_time"])
            phase_rows = [a for a in arrivals if a["pick_source_id"] in set(cluster["pick_ids"])]
            db.event.insert_one({
                "name": f"Earthquake {origin_time}", "cluster": cluster["_id"], "origin_time": origin_time.datetime,
                "arrivals": [{"_id": str(a["_id"]), "timestamp": str(UTCDateTime(a["timestamp"])), "type": a["phase_type"]} for a in phase_rows],
                "arrival_source": "phase_arrival" if "phase_arrival" in stages else "p_pick",
                "latitude": round(centre[0] + jitter[0], 6), "longitude": round(centre[1] + jitter[1], 6), "depth": depth,
                **extra, "modified_by": None, "arrival_ids": [a["_id"] for a in phase_rows], "magnitude_ids": [magnitude_id],
                "created_at": UTCDateTime().datetime, **result_fields(ctx), "scenario": True,
                "execution_meta": _meta(ctx, "locmag", simulated, stations_used=len(cluster["pick_ids"])),
            })
        added["event"] = db.event.count_documents(scope)
    return added
