"""execution_meta builder (DESIGN §3.2). Fields that were not computed are left out."""
from .profiles import STAGES, params
from .registry import variant


def model_variant(stage: str, tier: str, model: str = None) -> str:
    return variant(stage, tier, model or params(stage, tier).get("algorithm"))


def execution_meta(ctx: dict, upto: str, metrics: dict = None, variants: dict = None,
                   simulated: list = None, latency_ms: float = None, scenario: bool = False) -> dict:
    """Meta for a result produced at stage `upto`: stages before it that ran, and every disabled stage.
    `simulated` names the fields of this result that came from the tier's simulation profile,
    `scenario` marks a whole result made up by the Workbench scenario (PRD D9)."""
    order = list(STAGES)
    executed = [s for s in order[: order.index(upto) + 1] if s in ctx.get("stages", [])]
    meta = {
        "source": ctx.get("source", "live"),
        "lane_id": ctx.get("lane_id"),
        "run_id": ctx.get("run_id"),
        "profile_version": ctx.get("profile_version"),
        "mode": ctx.get("mode"),
        "preset": ctx.get("preset"),
        "stages_executed": executed,
        "stages_skipped": [s for s in order if s not in ctx.get("stages", [])],
        "tiers": {s: ctx["tiers"][s] for s in executed},
        "tier_status": {s: ctx.get("tier_status", {}).get(s) for s in executed if ctx.get("tier_status", {}).get(s)},
        "model_variants": variants or {s: model_variant(s, ctx["tiers"][s]) for s in executed},
        "credits": {"weight_per_station_hour": ctx.get("weight"), "billing_weight": ctx.get("billing_weight")},
        "degraded": ctx.get("degraded"),
    }
    if ctx.get("profile_versions"):
        meta["profile_versions"] = ctx["profile_versions"]
    if metrics:
        meta["metrics"] = metrics
    if simulated:
        meta["simulated"] = {upto: sorted(set(simulated))}
    if latency_ms is not None:
        meta["latency_ms"] = {upto: round(latency_ms, 1)}
    if scenario:
        meta["scenario"] = True
    return meta
