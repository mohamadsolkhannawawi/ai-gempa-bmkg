"""The only place that computes tier weights, credit estimates and charges (AGENTS.md).

Credits are stored as integer milli-credits (1 credit = 1000). Weights come from
`pricing_catalog` (seeded from shared/tier-profiles.json, edited by superadmin)."""
import json
import os
from functools import lru_cache
from pathlib import Path

HOURS_PER_MONTH = 720
MILLI = 1000

def _candidates(here: Path) -> list:
    # The image puts this file at /app/services/ (only 2 parents), a repo checkout deeper:
    # look for shared/ next to every parent instead of a fixed depth.
    return [
        os.getenv("TIER_PROFILES_PATH", ""),
        "/shared/tier-profiles.json",  # mounted by compose
        *(str(parent / "shared" / "tier-profiles.json") for parent in here.parents),  # repo checkout
    ]


_CANDIDATES = _candidates(Path(__file__).resolve())


@lru_cache(maxsize=1)
def profiles() -> dict:
    for candidate in _CANDIDATES:
        if candidate and os.path.isfile(candidate):
            with open(candidate, encoding="utf-8") as f:
                return json.load(f)
    raise RuntimeError("shared/tier-profiles.json not found; set TIER_PROFILES_PATH")


def registered_model(stage: str, tier: str):
    """Name of the trained model registered for (stage, tier) in tier-profiles.json `models`, or None."""
    entry = profiles().get("models", {}).get(stage, {}).get(tier)
    return (entry.get("model_id") or entry.get("file") or entry.get("entry")) if entry else None


def stages():
    return profiles()["stages"]


def tiers():
    return profiles()["tiers"]


def tier_rank(tier: str) -> int:
    return tiers().index(tier)


def to_credits(millicredits: int) -> float:
    return round(millicredits / MILLI, 3)


def preset_spec(preset: str) -> dict:
    tier = profiles()["presets"][preset]["tier"]
    return {stage: {"enabled": True, "tier": tier} for stage in stages()}


def default_preset() -> str:
    return next(k for k, v in profiles()["presets"].items() if v.get("default"))


def normalize_spec(spec: dict) -> dict:
    """Every stage present, disabled stages without a tier."""
    out = {}
    for stage in stages():
        entry = (spec or {}).get(stage) or {}
        enabled = bool(entry.get("enabled"))
        out[stage] = {"enabled": True, "tier": entry.get("tier")} if enabled else {"enabled": False}
    return out


class PricingService:
    def __init__(self, db=None):
        cfg = profiles()
        self.weights = dict(cfg["weights"])
        self.status = {stage: dict(cfg["default_status"][stage]) for stage in cfg["stages"]}
        self.stage_weights = {stage: dict(self.weights) for stage in cfg["stages"]}
        self.catalog_version = 0
        if db is not None:
            for row in db.pricing_catalog.find():
                if row.get("stage") in self.status and row.get("tier") in self.weights:
                    self.status[row["stage"]][row["tier"]] = row.get("status", "planned")
                    self.stage_weights[row["stage"]][row["tier"]] = int(row.get("weight", self.weights[row["tier"]]))
                    self.catalog_version = max(self.catalog_version, int(row.get("version", 0)))

    def tier_status(self, stage: str, tier: str) -> str:
        return self.status[stage][tier]

    def billing_weight(self, stage: str, tier: str) -> int:
        """Full weight for an available tier; a preview tier is billed like the nearest
        available tier below it (PRD D3, D8). A planned tier cannot be billed."""
        status = self.tier_status(stage, tier)
        if status == "available":
            return self.stage_weights[stage][tier]
        if status == "preview":
            for lower in reversed(tiers()[: tier_rank(tier)]):
                if self.tier_status(stage, lower) == "available":
                    return self.stage_weights[stage][lower]
            return self.stage_weights[stage][tiers()[0]]
        raise ValueError(f"{stage}/{tier} is planned and cannot be used")

    def lines(self, spec: dict) -> list:
        out = []
        for stage, entry in normalize_spec(spec).items():
            if not entry["enabled"]:
                out.append({"stage": stage, "enabled": False, "weight": 0, "billing_weight": 0})
                continue
            tier = entry["tier"]
            out.append(
                {
                    "stage": stage,
                    "enabled": True,
                    "tier": tier,
                    "status": self.tier_status(stage, tier),
                    "weight": self.stage_weights[stage][tier],
                    "billing_weight": self.billing_weight(stage, tier),
                }
            )
        return out

    def weight_per_station_hour(self, spec: dict) -> tuple[int, int]:
        """(full weight, billed weight) of a pipeline per station-hour."""
        lines = self.lines(spec)
        return sum(l["weight"] for l in lines), sum(l["billing_weight"] for l in lines)

    def charge(self, spec: dict, station_hours: float) -> int:
        """Milli-credits for processing `station_hours` with `spec`."""
        return round(self.weight_per_station_hour(spec)[1] * station_hours * MILLI)

    @staticmethod
    def charge_minutes(weighted_minutes: int) -> int:
        """Milli-credits for live use measured as the sum of billed weight x stations per minute."""
        return round(weighted_minutes * MILLI / 60)

    @staticmethod
    def charge_weight(billing_weight: int, station_hours: float) -> int:
        """Milli-credits at a weight fixed earlier (a Workbench run keeps the price it was quoted)."""
        return round(billing_weight * station_hours * MILLI)

    def monthly_estimate(self, spec: dict, station_count: int) -> int:
        return self.charge(spec, station_count * HOURS_PER_MONTH)
