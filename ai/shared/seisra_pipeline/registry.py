"""Which implementation runs a stage at a tier, and the configured output that stands in for
models that do not exist yet (DESIGN §5.4, PRD D9).

Per (stage, tier), in this order:
1. **model**: a trained file listed under `models` in shared/tier-profiles.json and present in
   MODELS_DIR. Keras files (`"file": "x.h5"`) replace the stage's CNN; a Python adapter
   (`"entry": "module:function"`, module inside MODELS_DIR) replaces the stage's algorithm.
2. **builtin**: the parametric algorithm of DESIGN §5.2 (always available).
3. **simulation**: when enabled, the tier's fields from `simulation` that neither 1 nor 2
   computed are added with deterministic values, and their names are recorded in
   `execution_meta.simulated`. Enabled for Workbench runs (`source = sandbox`) and, for demo
   servers only, for live data when SIMULATE_TIERS=1. Real values are never overwritten.
"""
import hashlib
import importlib
import os
import random
import sys
from functools import lru_cache

from .profiles import profiles

MODELS_DIR = os.getenv("MODELS_DIR", "/models")


def simulate_live() -> bool:
    return os.getenv("SIMULATE_TIERS", "0").strip().lower() in ("1", "true", "yes")


def simulation_on(ctx: dict) -> bool:
    return (ctx or {}).get("source") == "sandbox" or simulate_live()


# ------------------------------------------------------------------ models


def model_entry(stage: str, tier: str):
    """The `models` entry for (stage, tier) whose file exists, else None."""
    entry = profiles().get("models", {}).get(stage, {}).get(tier)
    if not entry:
        return None
    if entry.get("file") and not os.path.isfile(os.path.join(MODELS_DIR, entry["file"])):
        print(f"[registry] {stage}/{tier}: {entry['file']} not found in {MODELS_DIR}; using builtin")
        return None
    return entry


def keras_path(stage: str, tier: str, default: str) -> str:
    """Keras file for the stage's CNN at this tier: the registered model, else the builtin one."""
    entry = model_entry(stage, tier)
    return os.path.join(MODELS_DIR, entry["file"]) if entry and entry.get("file") else default


@lru_cache(maxsize=None)
def _load_entry(entry: str):
    module_name, _, func = entry.partition(":")
    if MODELS_DIR not in sys.path:
        sys.path.insert(0, MODELS_DIR)
    return getattr(importlib.import_module(module_name), func)


def adapter(stage: str, tier: str):
    """Python adapter registered for (stage, tier), or None. Call contract per stage: DESIGN §5.4."""
    entry = model_entry(stage, tier)
    return _load_entry(entry["entry"]) if entry and entry.get("entry") else None


def variant(stage: str, tier: str, builtin: str) -> str:
    """Name of what ran, for execution_meta.model_variants."""
    entry = model_entry(stage, tier)
    if entry:
        return f"{entry.get('model_id') or entry.get('file') or entry.get('entry')}[{tier}]"
    return f"{builtin}[{tier}]"


# ------------------------------------------------------------------ simulation


def _value(spec, rng):
    if isinstance(spec, dict):
        return {k: _value(v, rng) for k, v in spec.items()}
    if isinstance(spec, list) and len(spec) == 2 and all(isinstance(v, (int, float)) for v in spec):
        return round(rng.uniform(spec[0], spec[1]), 3)
    if isinstance(spec, list):
        return rng.choice(spec)
    return spec


def rng_for(*parts) -> random.Random:
    """Same inputs, same values: a result looks the same however often it is recomputed."""
    seed = hashlib.sha256("|".join(str(p) for p in parts).encode()).hexdigest()[:16]
    return random.Random(int(seed, 16))


def simulate(ctx: dict, stage: str, doc: dict, seed, part: str = None) -> list:
    """Add the tier's configured fields missing from `doc` (in place). Returns the names added.
    `part` selects a sub-profile (Phase Arrival: "P" or "S")."""
    if not simulation_on(ctx):
        return []
    tier = (ctx.get("tiers") or {}).get(stage)
    spec = profiles().get("simulation", {}).get(stage, {}).get(tier) or {}
    if part is not None:
        spec = spec.get(part, {})
    elif any(k in ("P", "S") for k in spec):
        return []
    rng = rng_for(ctx.get("lane_id"), stage, tier, seed, part)
    added = []
    for field, value_spec in spec.items():
        if field not in doc:
            doc[field] = _value(value_spec, rng)
            added.append(field)
    return added
