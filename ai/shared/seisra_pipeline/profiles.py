"""Tier parameters from shared/tier-profiles.json, the single source (AGENTS.md)."""
import json
import os
from functools import lru_cache
from pathlib import Path

STAGES = ("p_pick", "phase_arrival", "association", "locmag")

_CANDIDATES = (
    os.getenv("TIER_PROFILES_PATH", ""),
    "/shared/tier-profiles.json",  # mounted by compose
    # repo checkout: shared/ next to any parent (a fixed depth breaks when the package is copied shallower)
    *(str(parent / "shared" / "tier-profiles.json") for parent in Path(__file__).resolve().parents),
)


@lru_cache(maxsize=1)
def profiles() -> dict:
    for candidate in _CANDIDATES:
        if candidate and os.path.isfile(candidate):
            with open(candidate, encoding="utf-8") as f:
                return json.load(f)
    raise RuntimeError("shared/tier-profiles.json not found; set TIER_PROFILES_PATH")


def params(stage: str, tier: str) -> dict:
    return profiles()["params"][stage][tier]


def unavailable(stage: str, tier: str, doc: dict, reason: str, only=None) -> dict:
    """{field: reason} for the tier's extra fields (`fields` in tier-profiles) missing from `doc`.
    `only` limits the check to some of them (e.g. the S fields of an S arrival)."""
    expected = profiles().get("fields", {}).get(stage, {}).get(tier, [])
    return {f: reason for f in expected if f not in doc and (only is None or f in only)}
