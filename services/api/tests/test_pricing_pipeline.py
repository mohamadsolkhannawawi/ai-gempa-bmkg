"""F2.1-F2.5: tier profiles, PricingService (PRD §6.3 examples), compiler, pipeline profiles."""
import pytest

from conftest import db, make_org, member
from services.billing_service import seed_catalog
from services.pipeline_service import compile_spec
from services.pricing_service import MILLI, PricingService, preset_spec, profiles


def spec(**tiers):
    return {stage: ({"enabled": True, "tier": t} if t else {"enabled": False})
            for stage, t in {"p_pick": None, "phase_arrival": None, "association": None, "locmag": None, **tiers}.items()}


@pytest.fixture
def pricing():
    seed_catalog(db)
    return PricingService(db)


def test_profiles_cover_every_stage_and_tier():
    cfg = profiles()
    for stage in cfg["stages"]:
        assert set(cfg["params"][stage]) == set(cfg["tiers"])
        assert set(cfg["default_status"][stage]) == set(cfg["tiers"])


@pytest.mark.parametrize(
    "the_spec,stations,hours,expected_credits",
    [
        (preset_spec("standard"), 5, 720, 28_800),  # Gratis, 5 stasiun, Standard 24/7
        (preset_spec("standard"), 15, 720, 86_400),  # Basic, Standard
        (spec(p_pick="medium", association="medium"), 15, 720, 43_200),  # Custom hemat
        (preset_spec("presisi"), 15, 720, 151_200),  # P-Pick high is Preview: billed as medium
        # LocMag extra_high is Preview: billed like high (4), the nearest available tier below
        (spec(p_pick="medium", phase_arrival="medium", association="medium", locmag="extra_high"), 4, 2, 80),
    ],
)
def test_prd_examples(pricing, the_spec, stations, hours, expected_credits):
    assert pricing.charge(the_spec, stations * hours) == expected_credits * MILLI


def test_workbench_example_with_available_extra_high(pricing):
    db.pricing_catalog.update_one({"stage": "locmag", "tier": "extra_high"}, {"$set": {"status": "available"}})
    s = spec(p_pick="medium", phase_arrival="medium", association="medium", locmag="extra_high")
    assert PricingService(db).charge(s, 4 * 2) == 104 * MILLI  # PRD §6.3: 8 × 13


def test_presisi_when_everything_is_available(pricing):
    db.pricing_catalog.update_many({}, {"$set": {"status": "available"}})
    assert PricingService(db).charge(preset_spec("presisi"), 40 * 720) == 460_800 * MILLI


@pytest.mark.parametrize(
    "the_spec,context,code",
    [
        (spec(), "live", "NO_STAGE_ENABLED"),
        (spec(association="medium"), "live", "PPICK_REQUIRED_LIVE"),
        (spec(association="medium"), "workbench", "PICKS_INPUT_REQUIRED"),
        (spec(p_pick="medium", locmag="medium"), "live", "LOCMAG_NEEDS_ASSOCIATION"),
        (spec(p_pick="medium", association="low", locmag="high"), "live", "LOCMAG_HIGH_NEEDS_MULTI_STATION"),
    ],
)
def test_compile_errors(pricing, the_spec, context, code):
    result = compile_spec(the_spec, pricing, context)
    assert result["valid"] is False
    assert code in [e["code"] for e in result["errors"]]


def test_planned_tier_cannot_be_used(pricing):
    pricing.status["association"]["extra_high"] = "planned"  # superadmin can set a tier back to planned
    result = compile_spec(spec(p_pick="medium", association="extra_high"), pricing, "live")
    assert result["valid"] is False and "TIER_PLANNED" in [e["code"] for e in result["errors"]]


def test_compile_plan_limits_and_warnings(pricing):
    free = {"max_tier": "medium", "station_quota": 5}
    result = compile_spec(preset_spec("presisi"), pricing, "live", free, 3)
    assert "TIER_ABOVE_PLAN" in [e["code"] for e in result["errors"]]
    result = compile_spec(spec(p_pick="medium", association="medium", locmag="medium"), pricing, "live", free, 6)
    codes = [e["code"] for e in result["errors"]]
    assert "STATION_QUOTA_EXCEEDED" in codes
    assert "NO_S_PHASE" in [w["code"] for w in result["warnings"]]


def test_apply_custom_then_revert(client):
    org = make_org()
    admin = member(client, org, "adm", "org_admin")
    custom = {"mode": "custom", "stages": spec(p_pick="medium", association="medium")}
    applied = client.post("/api/v1/pipeline/apply", json=custom, headers=admin).json()["data"]
    assert applied["mode"] == "custom" and applied["version"] == 2 and applied["billing_weight"] == 4
    reverted = client.post("/api/v1/pipeline/revert-default", headers=admin).json()["data"]
    assert reverted["preset"] == "standard" and reverted["draft_spec"]["p_pick"]["tier"] == "medium"
    assert db.subscription_events.count_documents({"org_id": org["_id"]}) >= 3


def test_apply_rejects_tier_above_plan_and_operator(client):
    org = make_org()
    admin = member(client, org, "adm", "org_admin")
    res = client.post("/api/v1/pipeline/apply", json={"mode": "default", "preset": "presisi"}, headers=admin)
    assert res.status_code == 400 and res.json()["code"] == "TIER_ABOVE_PLAN"
    operator = member(client, org, "opi", "operator")
    assert client.post("/api/v1/pipeline/apply", json={"mode": "default"}, headers=operator).status_code == 403


def test_estimate_warns_when_credits_run_out(client):
    org = make_org()
    admin = member(client, org, "adm", "org_admin")
    data = client.post("/api/v1/pipeline/estimate", json={"stages": preset_spec("standard"), "station_count": 50},
                       headers=admin).json()["data"]
    assert data["monthly_credits_estimate"] == 288_000
    assert "CREDITS_INSUFFICIENT" in [w["code"] for w in data["warnings"]]


def test_catalog_lists_weights_status_and_presets(client):
    org = make_org()
    data = client.get("/api/v1/pipeline/catalog", headers=member(client, org, "ana", "viewer")).json()["data"]
    assert data["stages"]["p_pick"]["high"]["status"] == "preview"
    assert data["stages"]["p_pick"]["high"]["billing_weight"] == 2
    assert {p["id"]: p["billing_weight"] for p in data["presets"]}["standard"] == 8
    assert data["max_tier"] == "medium"


def test_tier_profile_lookup_works_at_image_depth():
    """Regression: in the image the module sits at /app/services/ and parents[3] raised IndexError."""
    from pathlib import PurePosixPath

    from services import pricing_service

    candidates = pricing_service._candidates(PurePosixPath("/app/services/pricing_service.py"))
    assert "/shared/tier-profiles.json" in candidates
    assert "/app/shared/tier-profiles.json" in candidates
