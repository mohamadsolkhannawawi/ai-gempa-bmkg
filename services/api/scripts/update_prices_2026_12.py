#!/usr/bin/env python3
"""One-off: move plan prices from the old seed values to the prices decided on 2026-12-16 (PRD D15).
A price superadmin already changed is left alone. Safe to run again. Prints what changed."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

CHANGES = [  # plan, field, old seed, new
    ("basic", "price_idr", 750_000, 599_000),
    ("pro", "price_idr", 2_000_000, 1_499_000),
    ("topup", "price_idr_per_10k", 100_000, 75_000),
]


def update(db) -> list:
    return [f"{plan}.{field}: {old} -> {new}" for plan, field, old, new in CHANGES
            if db.plans.update_one({"plan_id": plan, field: old}, {"$set": {field: new}}).modified_count]


if __name__ == "__main__":
    from configuration.database import get_db

    print("[prices]", update(get_db()) or "nothing to change")
