"""AI pipeline catalog, compiler, estimate and per-organization profile (DESIGN §4.1)."""
from datetime import timedelta

from fastapi import APIRouter, Body, Depends, Request

from auth import ADMIN_ROLES, get_current_user, require_role
from configuration.database import get_db
from services import billing_service
from services.lane_service import custom_lane_capacity_ok
from services.pipeline_service import (
    compile_spec,
    ensure_default_profile,
    issue,
    presets,
    profile_summary,
    save_profile,
)
from services.pricing_service import (
    PricingService,
    default_preset,
    normalize_spec,
    registered_model,
    preset_spec,
    profiles,
    stages,
    tiers,
    to_credits,
)
from utils import audit
from utils.errors import ApiError, forbidden, validation
from utils.util import get_response

router = APIRouter(prefix="/api/v1/pipeline", tags=["pipeline"], dependencies=[Depends(get_current_user)])


def _org_id(user):
    if not user.get("org_id"):
        raise forbidden("Akun ini belum terhubung ke organisasi")
    return user["org_id"]


def _plan(db, org_id):
    sub = billing_service.subscription(db, org_id)
    return billing_service.plan_doc(db, sub["plan_id"]) if sub else None


def _model_cards(db):
    cards = {}
    for card in db.model_registry.find().sort("released_at", -1):
        cards.setdefault((card["stage"], card["tier"]), card)
    return cards


@router.get("/catalog")
async def catalog(user: dict = Depends(get_current_user)):
    db = get_db()
    pricing = PricingService(db)
    cards = _model_cards(db)
    out = {}
    for stage in stages():
        out[stage] = {}
        for tier in tiers():
            card = cards.get((stage, tier))
            entry = {"weight": pricing.stage_weights[stage][tier], "status": pricing.tier_status(stage, tier),
                     "algorithm": profiles()["params"][stage][tier]["algorithm"],
                     "fields": profiles().get("fields", {}).get(stage, {}).get(tier, [])}
            if entry["status"] != "planned":
                entry["billing_weight"] = pricing.billing_weight(stage, tier)
            if card:
                entry["model_card"] = {k: card.get(k) for k in ("model_id", "version", "metrics", "benchmark_version")}
            model = registered_model(stage, tier)
            if model:
                entry["model"] = model  # trained model registered for this tier (DESIGN §5.4)
            out[stage][tier] = entry
    preset_rows = []
    for preset in presets():
        weight, billed = pricing.weight_per_station_hour(preset_spec(preset["id"]))
        preset_rows.append({**preset, "weight_per_station_hour": weight, "billing_weight": billed})
    plan = _plan(db, user["org_id"]) if user.get("org_id") else None
    return get_response(
        True,
        "ok",
        {
            "stages": out,
            "presets": preset_rows,
            "tiers": tiers(),
            "max_tier": plan["max_tier"] if plan else None,
            "catalog_version": pricing.catalog_version,
        },
    )


@router.get("/profile")
async def profile(user: dict = Depends(get_current_user)):
    db = get_db()
    return get_response(True, "ok", profile_summary(ensure_default_profile(db, _org_id(user), PricingService(db))))


def _spec_from(body):
    spec = body.get("stages")
    if not isinstance(spec, dict):
        raise validation("`stages` wajib berupa objek per fase")
    return normalize_spec(spec)


@router.post("/compile")
async def compile_pipeline(body: dict = Body(...), user: dict = Depends(get_current_user)):
    db = get_db()
    context = body.get("context", "live")
    if context not in ("live", "workbench"):
        raise validation("context harus live atau workbench")
    org_id = user.get("org_id")
    plan = _plan(db, org_id) if org_id else None
    station_count = billing_service.stations_used(db, org_id) if org_id and context == "live" else None
    result = compile_spec(_spec_from(body), PricingService(db), context, plan, station_count, body.get("inputs"))
    return get_response(True, "ok", result)


def _estimate(db, org_id, spec, station_count=None):
    pricing = PricingService(db)
    plan = _plan(db, org_id)
    result = compile_spec(spec, pricing, "live", plan, None)
    stations = billing_service.stations_used(db, org_id) if station_count is None else station_count
    blocking = any(e["code"] in ("TIER_UNKNOWN", "TIER_PLANNED") for e in result["errors"])
    lines = [] if blocking else pricing.lines(spec)
    weight = sum(l["weight"] for l in lines)
    billed = sum(l["billing_weight"] for l in lines)
    monthly = 0 if blocking else pricing.monthly_estimate(spec, stations)
    rate = 0 if blocking else pricing.charge(spec, stations)  # milli-credits per hour
    bal = billing_service.balance(db, org_id)
    exhaust = billing_service.now() + timedelta(hours=bal["left"] / rate) if rate and bal["left"] > 0 else None
    warnings = list(result["warnings"])
    period_end = bal.get("period_end")
    if exhaust and period_end and exhaust < period_end:
        warnings.append(issue("CREDITS_INSUFFICIENT"))
    return {
        **result,
        "warnings": warnings,
        "lines": lines,
        "weight_per_station_hour": weight,
        "billing_weight": billed,
        "station_count": stations,
        "monthly_credits_estimate": to_credits(monthly),
        "credits_left": to_credits(bal["left"]),
        "exhaust_date_estimate": exhaust,
        "period_end": period_end,
    }


@router.post("/estimate")
async def estimate(body: dict = Body(...), user: dict = Depends(get_current_user)):
    db = get_db()
    return get_response(True, "ok", _estimate(db, _org_id(user), _spec_from(body), body.get("station_count")))


@router.post("/apply")
async def apply(request: Request, body: dict = Body(...), user: dict = Depends(require_role(*ADMIN_ROLES))):
    db = get_db()
    org_id = _org_id(user)
    pricing = PricingService(db)
    mode = body.get("mode")
    if mode == "default":
        preset = body.get("preset") or default_preset()
        if preset not in profiles()["presets"]:
            raise validation("Preset tidak dikenal")
        spec = preset_spec(preset)
    elif mode == "custom":
        preset = None
        spec = _spec_from(body)
    else:
        raise validation("mode harus default atau custom")
    result = compile_spec(spec, pricing, "live", _plan(db, org_id), billing_service.stations_used(db, org_id))
    if not result["valid"]:
        first = result["errors"][0]
        raise ApiError(400, first["code"], first["message"], result)
    if not custom_lane_capacity_ok(db, spec):
        raise ApiError(409, "LANES_FULL", "Kapasitas pipeline custom live sedang penuh; pakai preset atau hubungi admin")
    current = ensure_default_profile(db, org_id, pricing)
    draft = current["spec"] if current["mode"] == "custom" and mode == "default" else None
    saved = save_profile(db, org_id, user["_id"], mode, spec, pricing, preset=preset, draft_spec=draft)
    audit.record(db, request, user, "pipeline.apply", "pipeline_profile", saved.get("_id"), org_id=org_id,
                 detail={"mode": mode, "preset": preset, "version": saved.get("version"), "spec_hash": saved.get("spec_hash")})
    return get_response(True, "pipeline diterapkan", profile_summary(saved))


@router.post("/revert-default")
async def revert_default(request: Request, user: dict = Depends(require_role(*ADMIN_ROLES))):
    db = get_db()
    org_id = _org_id(user)
    pricing = PricingService(db)
    current = ensure_default_profile(db, org_id, pricing)
    preset = default_preset()
    saved = save_profile(
        db, org_id, user["_id"], "default", preset_spec(preset), pricing, preset=preset,
        draft_spec=current["spec"] if current["mode"] == "custom" else None, reason="reverted_default",
    )
    audit.record(db, request, user, "pipeline.revert_default", "pipeline_profile", saved.get("_id"), org_id=org_id,
                 detail={"preset": preset, "version": saved.get("version"), "from_mode": current["mode"]})
    return get_response(True, "kembali ke pipeline default", profile_summary(saved))
