"""Background jobs of the `jobs` service (ARCHITECTURE §4.8, F3.9-F3.10).

Run with `python3 -m jobs.run`. Each job is idempotent, so a restart or a late run only
catches up; the hourly meter skips an hour that already has its ledger entry."""
import json
import os
import time
import traceback
from datetime import datetime, timedelta, timezone

import redis

from configuration.database import get_db
from services import billing_service
from services.lane_service import effective, sync_lanes
from services.pipeline_service import active_profile
from services.pricing_service import PricingService

TICK_SEC = 60


def now():
    return datetime.now(timezone.utc)


def _redis():
    return redis.Redis(host=os.getenv("redis_host", "redis"), port=int(os.getenv("redis_port", "6379")),
                       socket_timeout=2, socket_connect_timeout=2)


def station_sent_data(r, station, since_epoch) -> bool:
    """True when the station's newest waveform in Redis is younger than `since_epoch`.
    Seedlink stores each chunk with expiration_timestamp = arrival + 1800 s."""
    location = station.get("location") or ""
    for channel in station.get("channel") or []:
        raw = r.lindex(f"{station.get('network')}.{station.get('code')}.{location}.{channel}_history", -1)
        if raw is not None and float(json.loads(raw).get("expiration_timestamp") or 0) - 1800 >= since_epoch:
            return True
    return False


def usage_meter(db, r, hour_start: datetime):
    """Charge each organization for the live station-hours of `hour_start` (PRD §6.1)."""
    ref = f"meter:{hour_start:%Y-%m-%dT%H}"
    since = hour_start.timestamp()
    for org in db.organizations.find({"status": {"$ne": "frozen"}}):
        if db.credit_ledger.find_one({"org_id": org["_id"], "ref": ref}):
            continue  # already charged for this hour
        profile = active_profile(db, org["_id"])
        if profile is None:
            continue
        spec, station_ids, degraded = effective(db, org, profile)
        if degraded:
            continue  # the fallback lane is free
        stations = list(db.station.find({"_id": {"$in": station_ids}}))
        active = sum(1 for s in stations if station_sent_data(r, s, since))
        amount = PricingService(db).charge(spec, active)
        if amount:
            billing_service.charge(db, org["_id"], amount, "live", ref=ref)


def _notify(db, org_id, kind, period_start):
    """One notification of each kind per subscription period."""
    if db.notifications.find_one({"org_id": org_id, "type": kind, "period": period_start}) is None:
        db.notifications.insert_one({"org_id": org_id, "type": kind, "period": period_start, "read_by": [], "at": now()})


def credit_guard(db):
    """80% warning; at 0 credits switch the organization to the fallback lane, and back after a top-up
    or a new period (PRD BR6)."""
    changed = False
    for org in db.organizations.find():
        bal = billing_service.balance(db, org["_id"])
        period = bal.get("period_start")
        granted = bal.get("plan_granted") or 0
        if granted and bal["used"] >= 0.8 * granted:
            _notify(db, org["_id"], "credits_80", period)
        exhausted = bal["exhausted"]
        if exhausted and not org.get("credits_exhausted"):
            db.organizations.update_one({"_id": org["_id"]}, {"$set": {"credits_exhausted": True}})
            _notify(db, org["_id"], "credits_100", period)
            _notify(db, org["_id"], "fallback_on", period)
            db.subscription_events.insert_one({"org_id": org["_id"], "type": "credits_exhausted", "at": now()})
            changed = True
        elif not exhausted and org.get("credits_exhausted"):
            db.organizations.update_one({"_id": org["_id"]}, {"$set": {"credits_exhausted": False}})
            db.notifications.insert_one({"org_id": org["_id"], "type": "fallback_off", "period": period, "read_by": [], "at": now()})
            db.subscription_events.insert_one({"org_id": org["_id"], "type": "credits_restored", "at": now()})
            changed = True
    if changed:
        sync_lanes(db)


def settle_runs(db):
    """Failed Workbench runs give their reserved credits back once (F4.3)."""
    for run in db.analysis_runs.find({"status": "failed", "refunded": {"$ne": True}}):
        billing_service.refund(db, run["org_id"], run.get("credits_reserved") or 0, ref=run["run_id"], kind="workbench")
        db.analysis_runs.update_one({"_id": run["_id"]}, {"$set": {"refunded": True, "credits_charged": 0}})


def period_rollover(db):
    """Reading a subscription rolls it into the current period and grants its credits."""
    for sub in db.subscriptions.find({}, {"org_id": 1}):
        billing_service.subscription(db, sub["org_id"])


def _profile_at(db, org_id, when):
    return db.pipeline_profiles.find_one({"org_id": org_id, "created_at": {"$lte": when}}, sort=[("created_at", -1)])


def compliance_audit(db, since: datetime):
    """Every live result must carry the tiers of the profile its organizations had when it was made
    (PRD G4). Mismatches become alerts for superadmin."""
    mismatches = 0
    for collection in ("pick", "cluster", "event"):
        for doc in db[collection].find({"source": "live", "created_at": {"$gte": since}, "execution_meta": {"$exists": True}}):
            meta = doc["execution_meta"]
            if meta.get("degraded"):
                continue
            for org_id in doc.get("org_ids", []):
                profile = _profile_at(db, org_id, doc["created_at"])
                if profile is None:
                    continue
                expected = {s: e["tier"] for s, e in profile["spec"].items() if e.get("enabled") and s in meta.get("tiers", {})}
                if expected != meta.get("tiers"):
                    mismatches += 1
                    db.alerts.update_one(
                        {"type": "compliance_mismatch", "collection": collection, "doc_id": doc["_id"], "org_id": org_id},
                        {"$setOnInsert": {"expected": expected, "actual": meta.get("tiers"), "at": now(), "resolved": False}},
                        upsert=True,
                    )
    return mismatches


def ledger_reconcile(db):
    """Integrity checks: each meter hour charged once, plan buckets never below zero."""
    seen = {}
    for row in db.credit_ledger.find({"ref": {"$regex": "^meter:"}, "bucket": "plan"}):
        key = (row["org_id"], row["ref"])
        seen[key] = seen.get(key, 0) + 1
    for (org_id, ref), count in seen.items():
        if count > 1:
            db.alerts.update_one({"type": "ledger_duplicate", "org_id": org_id, "ref": ref},
                                 {"$setOnInsert": {"count": count, "at": now(), "resolved": False}}, upsert=True)
    for sub in db.subscriptions.find():
        if billing_service.balance(db, sub["org_id"])["plan_left"] < 0:
            db.alerts.update_one({"type": "ledger_negative_plan", "org_id": sub["org_id"], "period": sub["period_start"]},
                                 {"$setOnInsert": {"at": now(), "resolved": False}}, upsert=True)


def run_forever():
    db = get_db()
    r = _redis()
    last = {"hour": None, "day": None}
    print("[jobs] started")
    while True:
        try:
            current = now()
            hour = current.replace(minute=0, second=0, microsecond=0)
            if last["hour"] != hour:
                usage_meter(db, r, hour - timedelta(hours=1))
                compliance_audit(db, hour - timedelta(hours=1))
                last["hour"] = hour
            settle_runs(db)
            credit_guard(db)
            if last["day"] != current.date():
                period_rollover(db)
                ledger_reconcile(db)
                last["day"] = current.date()
        except Exception:
            traceback.print_exc()
        time.sleep(TICK_SEC)


if __name__ == "__main__":
    run_forever()
