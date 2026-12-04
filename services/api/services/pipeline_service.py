"""Pipeline compiler and per-organization pipeline profiles (DESIGN §4.1, F2.4-F2.5)."""
import hashlib
import json
from datetime import datetime, timezone

from services.pricing_service import (
    default_preset,
    normalize_spec,
    preset_spec,
    profiles,
    tier_rank,
    tiers,
)

# Called with (db, org_id) whenever an organization's live profile changes (lane manager, F3.2)
_on_profile_changed = []


def on_profile_changed(callback):
    _on_profile_changed.append(callback)
    return callback


MESSAGES = {
    "NO_STAGE_ENABLED": "Aktifkan minimal satu fase.",
    "PPICK_REQUIRED_LIVE": "P-Pick wajib aktif untuk data live: fase lain membutuhkan pick.",
    "LOCMAG_NEEDS_ASSOCIATION": "LocMag membutuhkan Association (atau unggahan cluster di Workbench).",
    "PICKS_INPUT_REQUIRED": "P-Pick mati: unggah CSV pick sebagai input.",
    "TIER_ABOVE_PLAN": "Tier ini tidak tersedia di plan Anda.",
    "TIER_PLANNED": "Tier ini belum tersedia.",
    "TIER_UNKNOWN": "Tier tidak dikenal.",
    "LOCMAG_HIGH_NEEDS_MULTI_STATION": "LocMag High ke atas membutuhkan Association minimal Medium.",
    "STATION_QUOTA_EXCEEDED": "Jumlah stasiun aktif melebihi kuota plan.",
    "NO_S_PHASE": "Phase Arrival mati: LocMag memakai waktu P dari P-Pick, tanpa fase S.",
    "TIER_PREVIEW": "Tier Preview: model khususnya belum lulus benchmark; kredit dihitung seperti tier di bawahnya.",
    "CREDITS_INSUFFICIENT": "Perkiraan pemakaian bulan ini melebihi sisa kredit.",
}


def issue(code, stage=None):
    out = {"code": code, "message": MESSAGES[code]}
    if stage:
        out["stage"] = stage
    return out


def spec_hash(spec: dict) -> str:
    canonical = json.dumps(normalize_spec(spec), sort_keys=True, separators=(",", ":"))
    return "sha256:" + hashlib.sha256(canonical.encode()).hexdigest()


def compile_spec(spec, pricing, context="live", plan=None, station_count=None, inputs=None) -> dict:
    spec = normalize_spec(spec)
    inputs = inputs or {}
    errors, warnings, tier_status = [], [], {}
    enabled = {stage: entry["enabled"] for stage, entry in spec.items()}

    for stage, entry in spec.items():
        if not entry["enabled"]:
            continue
        tier = entry.get("tier")
        if tier not in tiers():
            errors.append(issue("TIER_UNKNOWN", stage))
            continue
        status = pricing.tier_status(stage, tier)
        tier_status[stage] = status
        if status == "planned":
            errors.append(issue("TIER_PLANNED", stage))
        elif plan and tier_rank(tier) > tier_rank(plan["max_tier"]):
            errors.append(issue("TIER_ABOVE_PLAN", stage))
        elif status == "preview":
            warnings.append(issue("TIER_PREVIEW", stage))

    if not any(enabled.values()):
        errors.append(issue("NO_STAGE_ENABLED"))
    if not enabled["p_pick"]:
        if context == "live":
            errors.append(issue("PPICK_REQUIRED_LIVE", "p_pick"))
        elif any(enabled.values()) and not inputs.get("picks"):
            errors.append(issue("PICKS_INPUT_REQUIRED", "p_pick"))
    if enabled["locmag"] and not enabled["association"]:
        if context == "live" or not inputs.get("clusters"):
            errors.append(issue("LOCMAG_NEEDS_ASSOCIATION", "locmag"))
    if (
        enabled["locmag"]
        and enabled["association"]
        and spec["locmag"].get("tier") in tiers()
        and spec["association"].get("tier") in tiers()
        and tier_rank(spec["locmag"]["tier"]) >= tier_rank("high")
        and spec["association"]["tier"] == "low"
    ):
        errors.append(issue("LOCMAG_HIGH_NEEDS_MULTI_STATION", "locmag"))
    if enabled["locmag"] and not enabled["phase_arrival"]:
        warnings.append(issue("NO_S_PHASE", "phase_arrival"))
    if plan and station_count is not None and station_count > plan["station_quota"]:
        errors.append(issue("STATION_QUOTA_EXCEEDED"))

    return {
        "valid": not errors,
        "errors": errors,
        "warnings": warnings,
        "spec_hash": spec_hash(spec),
        "tier_status": tier_status,
    }


def presets() -> list:
    out = []
    for key, preset in profiles()["presets"].items():
        out.append({"id": key, "name": preset["name"], "tier": preset["tier"], "default": bool(preset.get("default"))})
    return out


def detect_preset(spec: dict):
    spec = normalize_spec(spec)
    for key in profiles()["presets"]:
        if spec == normalize_spec(preset_spec(key)):
            return key
    return None


def active_profile(db, org_id):
    return db.pipeline_profiles.find_one({"org_id": org_id, "active": True})


def save_profile(db, org_id, actor_id, mode, spec, pricing, preset=None, draft_spec=None, reason="pipeline_changed"):
    """Store a new active profile version; the previous one stays as history."""
    spec = normalize_spec(spec)
    previous = active_profile(db, org_id)
    version = (previous or {}).get("version", 0) + 1
    weight, billing_weight = pricing.weight_per_station_hour(spec)
    doc = {
        "org_id": org_id,
        "mode": mode,
        "preset": preset if mode == "default" else detect_preset(spec),
        "spec": spec,
        "spec_hash": spec_hash(spec),
        "version": version,
        "weight": weight,
        "billing_weight": billing_weight,
        "active": True,
        "draft_spec": draft_spec if draft_spec is not None else (previous or {}).get("draft_spec"),
        "created_by": actor_id,
        "created_at": datetime.now(timezone.utc),
    }
    if previous:
        db.pipeline_profiles.update_one({"_id": previous["_id"]}, {"$set": {"active": False}})
    doc["_id"] = db.pipeline_profiles.insert_one(doc).inserted_id
    db.subscription_events.insert_one(
        {
            "org_id": org_id,
            "type": reason,
            "from": (previous or {}).get("spec"),
            "to": spec,
            "actor_id": actor_id,
            "at": doc["created_at"],
        }
    )
    for callback in _on_profile_changed:
        callback(db, org_id)
    return doc


def ensure_default_profile(db, org_id, pricing):
    profile = active_profile(db, org_id)
    if profile is None:
        preset = default_preset()
        profile = save_profile(db, org_id, None, "default", preset_spec(preset), pricing, preset=preset, reason="created")
    return profile


def profile_summary(profile) -> dict:
    if profile is None:
        return None
    return {
        "mode": profile["mode"],
        "preset": profile.get("preset"),
        "version": profile["version"],
        "spec": profile["spec"],
        "tiers": {s: e["tier"] for s, e in profile["spec"].items() if e.get("enabled")},
        "weight_per_station_hour": profile["weight"],
        "billing_weight": profile["billing_weight"],
        "draft_spec": profile.get("draft_spec"),
    }
