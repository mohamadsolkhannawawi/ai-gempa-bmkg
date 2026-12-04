"""Live lanes: one execution path per distinct pipeline (ARCHITECTURE §4.1, §4.4, F3.2/F3.10).

Organizations with the same effective spec share a lane, so compute grows with the number
of distinct pipelines, not with the number of organizations. The AI workers read the
`pipeline_lanes` collection (cached for 10 s), so a change needs no restart."""
import os
from datetime import datetime, timezone

from bson import ObjectId

from services.pipeline_service import active_profile, detect_preset, on_profile_changed, spec_hash
from services.pricing_service import PricingService, normalize_spec, profiles

PREFIX = {"hemat": "hem", "standard": "std", "presisi": "pre"}


def lane_id_for(spec, preset, degraded) -> str:
    prefix = "fb" if degraded else PREFIX.get(preset, "cus")
    return f"{prefix}-{spec_hash(spec)[7:13]}"


def fallback_spec(spec) -> dict:
    low = profiles()["fallback"]["tier"]
    return {s: ({"enabled": True, "tier": low} if e.get("enabled") else {"enabled": False}) for s, e in normalize_spec(spec).items()}


def effective(db, org, profile):
    """(spec, stations, degraded) the organization runs right now."""
    stations = [l["station_id"] for l in db.org_stations.find({"org_id": org["_id"], "enabled": True}).sort("added_at", 1)]
    spec = normalize_spec(profile["spec"])
    if not org.get("credits_exhausted"):
        return spec, stations, None
    priority = [ObjectId(s) for s in (org.get("settings") or {}).get("fallback_station_ids") or []]
    # shortcut: without a priority list the oldest stations are kept; PRD suggests "most events", needs event counts per station
    ordered = [s for s in priority if s in stations] + [s for s in stations if s not in priority]
    return fallback_spec(spec), ordered[: profiles()["fallback"]["max_stations"]], {"reason": "quota_exhausted"}


def desired_lanes(db) -> dict:
    pricing = PricingService(db)
    lanes = {}
    for org in db.organizations.find({"status": {"$ne": "frozen"}}):
        profile = active_profile(db, org["_id"])
        if profile is None:
            continue
        spec, stations, degraded = effective(db, org, profile)
        if not stations:
            continue
        preset = None if degraded else detect_preset(spec)
        lane_id = lane_id_for(spec, preset, degraded)
        weight, billing_weight = pricing.weight_per_station_hour(spec)
        lane = lanes.setdefault(
            lane_id,
            {
                "lane_id": lane_id,
                "source": "live",
                "spec": spec,
                "spec_hash": spec_hash(spec),
                "mode": "default" if preset else "custom",
                "preset": preset,
                "weight": weight,
                "billing_weight": 0 if degraded else billing_weight,  # the fallback lane is free (PRD BR6)
                "tier_status": {s: pricing.tier_status(s, e["tier"]) for s, e in spec.items() if e.get("enabled")},
                "degraded": degraded,
                "stations": [],
                "org_ids": [],
                "profile_versions": {},
            },
        )
        lane["org_ids"].append(org["_id"])
        lane["profile_versions"][str(org["_id"])] = profile["version"]
        lane["stations"].extend(s for s in stations if s not in lane["stations"])
    return lanes


def sync_lanes(db, org_id=None):
    """Write the desired lanes; bump `version` only when a lane's content changed."""
    desired = desired_lanes(db)
    now = datetime.now(timezone.utc)
    for lane_id, lane in desired.items():
        current = db.pipeline_lanes.find_one({"lane_id": lane_id})
        same = current and all(current.get(k) == lane[k] for k in ("spec", "stations", "org_ids", "profile_versions", "degraded"))
        if same:
            continue
        lane["version"] = (current or {}).get("version", 0) + 1
        lane["updated_at"] = now
        db.pipeline_lanes.update_one({"lane_id": lane_id}, {"$set": lane}, upsert=True)
    db.pipeline_lanes.delete_many({"source": "live", "lane_id": {"$nin": list(desired)}})


def custom_lane_capacity_ok(db, spec) -> bool:
    """MAX_CUSTOM_LANES limits distinct custom live pipelines (ARCHITECTURE §4.1)."""
    spec = normalize_spec(spec)
    if detect_preset(spec):
        return True
    wanted = spec_hash(spec)
    custom = {l["spec_hash"] for l in db.pipeline_lanes.find({"source": "live", "preset": None, "degraded": None})}
    return wanted in custom or len(custom) < int(os.getenv("MAX_CUSTOM_LANES", "10"))


@on_profile_changed
def _profile_changed(db, org_id):
    sync_lanes(db, org_id)
