"""Background jobs of the `jobs` service (ARCHITECTURE §4.8, F3.9-F3.10).

Run with `python3 -m jobs.run`. Each job is idempotent, so a restart or a late run only
catches up. Live use is measured every minute (`usage_minutes`) and written to the ledger once per
closed hour; an hour that already has its ledger entry is never charged again."""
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
ACTIVE_SEC = 300  # a station counts for a minute when it delivered data in the 5 minutes before it
RUN_MAX = timedelta(hours=6)  # a run still "running" after this was lost with its runner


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


def usage_sample(db, r, at: datetime):
    """Record this minute's billed weight x sending stations per organization (PRD §6.1). Pipeline,
    station and fallback changes therefore count from the minute they happen. One value per minute,
    so a repeated sample cannot count twice."""
    hour = at.replace(minute=0, second=0, microsecond=0)
    pricing = PricingService(db)
    sending = {}
    for org in db.organizations.find({"status": {"$ne": "frozen"}}):
        profile = active_profile(db, org["_id"])
        if profile is None:
            continue
        spec, station_ids, degraded = effective(db, org, profile)
        if degraded or not station_ids:
            continue  # the fallback lane is free
        missing = [s for s in station_ids if s not in sending]
        for station in db.station.find({"_id": {"$in": missing}}) if missing else []:
            sending[station["_id"]] = station_sent_data(r, station, at.timestamp() - ACTIVE_SEC)
        units = pricing.weight_per_station_hour(spec)[1] * sum(1 for s in station_ids if sending.get(s))
        if units:
            db.usage_minutes.update_one(
                {"org_id": org["_id"], "hour": hour, "charged": False},
                {"$set": {f"minutes.{at:%M}": units}}, upsert=True)


def usage_meter(db, before: datetime):
    """Charge every measured hour that closed before `before`, also after the job was down."""
    for row in list(db.usage_minutes.find({"charged": False, "hour": {"$lt": before}})):
        ref = f"meter:{row['hour']:%Y-%m-%dT%H}"
        if not db.credit_ledger.find_one({"org_id": row["org_id"], "ref": ref}):
            amount = PricingService.charge_minutes(sum(row["minutes"].values()))
            billing_service.charge(db, row["org_id"], amount, "live", ref=ref)
        db.usage_minutes.update_one({"_id": row["_id"]}, {"$set": {"charged": True}})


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
        if bal["available"] and bal["used"] >= 0.8 * bal["available"]:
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
    """Return what failed runs reserved and what finished runs did not use (F4.3)."""
    db.analysis_runs.update_many(
        {"status": "running", "started_at": {"$lt": now() - RUN_MAX}},
        {"$set": {"status": "failed", "error": "runner stopped before the run finished", "finished_at": now()}})
    for run in list(db.analysis_runs.find({"$or": [
            {"status": "failed", "refunded": {"$ne": True}},
            {"status": "done", "processed_station_hours": {"$exists": True}, "settled": {"$ne": True}}]})):
        billing_service.settle_run(db, run)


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
    for invoice in db.invoices.find({"status": "paid", "fulfillment": "tracked", "fulfilled_at": {"$exists": False},
                                     "marked_at": {"$lt": now() - timedelta(minutes=10)}}):
        db.alerts.update_one({"type": "invoice_not_fulfilled", "org_id": invoice["org_id"], "ref": invoice["number"]},
                             {"$setOnInsert": {"at": now(), "resolved": False}}, upsert=True)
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
            usage_sample(db, r, current)
            if last["hour"] != hour:
                usage_meter(db, hour)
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
        time.sleep(TICK_SEC - time.time() % TICK_SEC)  # once in every clock minute


if __name__ == "__main__":
    run_forever()
