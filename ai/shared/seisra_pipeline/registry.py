"""Which implementation runs a stage at a tier (DESIGN §5.4).

Per (stage, tier), in this order:
1. **model**: a trained file listed under `models` in shared/tier-profiles.json and present in
   MODELS_DIR. Keras files (`"file": "x.h5"`) replace the stage's CNN; a Python adapter
   (`"entry": "module:function"`, module inside MODELS_DIR) replaces the stage's algorithm.
2. **builtin**: the parametric algorithm of DESIGN §5.2 (always available).
Fields neither computes are left out; `execution_meta.unavailable` says why (PRD D10).
"""
import importlib
import os
import sys
from functools import lru_cache

from .profiles import profiles

MODELS_DIR = os.getenv("MODELS_DIR", "/models")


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
