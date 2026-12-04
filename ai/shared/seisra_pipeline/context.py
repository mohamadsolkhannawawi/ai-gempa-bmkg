"""pipeline_ctx: the envelope every message carries after ingest (DESIGN §3.1), and the lane
directory the API maintains in the `pipeline_lanes` collection (ARCHITECTURE §4.1)."""
import time

from bson import ObjectId

from .profiles import STAGES, params


class LaneDirectory:
    """Live lanes from MongoDB, refreshed every `ttl` seconds so profile changes need no restart."""

    def __init__(self, db, ttl: float = 10.0):
        self.db = db
        self.ttl = ttl
        self._loaded_at = 0.0
        self._lanes = []

    def lanes(self) -> list:
        if time.monotonic() - self._loaded_at > self.ttl:
            self._lanes = list(self.db["pipeline_lanes"].find({"source": "live"}))
            self._loaded_at = time.monotonic()
        return self._lanes

    def for_station(self, station_id) -> list:
        sid = str(station_id)
        return [lane for lane in self.lanes() if sid in {str(s) for s in lane.get("stations", [])}]


def ctx_from_lane(lane: dict) -> dict:
    return {
        "lane_id": lane["lane_id"],
        "org_ids": [str(o) for o in lane.get("org_ids", [])],
        "run_id": lane.get("run_id"),
        "source": lane.get("source", "live"),
        "profile_version": lane.get("version"),
        "profile_versions": {str(k): v for k, v in (lane.get("profile_versions") or {}).items()},
        "mode": lane.get("mode"),
        "preset": lane.get("preset"),
        "stages": [s for s in STAGES if lane["spec"].get(s, {}).get("enabled")],
        "tiers": {s: e["tier"] for s, e in lane["spec"].items() if e.get("enabled")},
        "tier_status": lane.get("tier_status", {}),
        "billing_weight": lane.get("billing_weight"),
        "weight": lane.get("weight"),
        "degraded": lane.get("degraded"),
    }


def enabled(ctx: dict, stage: str) -> bool:
    return stage in (ctx or {}).get("stages", [])


def tier(ctx: dict, stage: str):
    return (ctx or {}).get("tiers", {}).get(stage)


def stage_params(ctx: dict, stage: str) -> dict:
    return params(stage, tier(ctx, stage))


def redis_key(ctx: dict, key: str) -> str:
    """Keys whose content differs per lane carry the lane prefix (DESIGN §3.4)."""
    return f"{ctx['lane_id']}:{key}"


def result_fields(ctx: dict) -> dict:
    """Fields every result document stores: who may see it and where it came from."""
    org_ids = []
    for org in ctx.get("org_ids", []):
        try:
            org_ids.append(ObjectId(org))
        except Exception:
            org_ids.append(org)
    return {"org_ids": org_ids, "source": ctx.get("source", "live"), "run_id": ctx.get("run_id"), "lane_id": ctx.get("lane_id")}
