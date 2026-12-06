"""Plans, subscriptions, the credit ledger, quotes and invoices (PRD §6, DESIGN §4.2, F2.2-F2.7).

Ledger rules: append-only `credit_ledger`, integer milli-credits, two buckets. `plan` credits
belong to one subscription period and do not roll over; `topup` credits form one pool that
expires 12 months after the last top-up. Usage takes plan credits first, then top-up."""
import secrets
from datetime import datetime, timedelta, timezone

from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

import services.lane_service  # noqa: F401  (registers the lane sync hook on profile changes)
from services.org_service import on_org_created
from services.pipeline_service import ensure_default_profile, active_profile, profile_summary, save_profile, compile_spec
from services.pricing_service import (
    HOURS_PER_MONTH,
    MILLI,
    PricingService,
    default_preset,
    preset_spec,
    profiles,
    tier_rank,
    to_credits,
)

PERIOD = timedelta(days=30)
TOPUP_VALIDITY = timedelta(days=365)
QUOTE_TTL = timedelta(minutes=15)
TOPUP_PRICE_IDR_PER_10K = 100_000  # seed value; superadmin can change it on the topup plan row
FREE_PLAN = "free"

# Seed values from PRD §6.2. Superadmin edits them in the database (/admin/plans).
SEED_PLANS = [
    {"plan_id": "free", "name": "Gratis", "price_idr": 0, "monthly_credits": 30_000, "station_quota": 5,
     "max_tier": "medium", "is_default": True, "is_free": True, "purchasable": True, "sort": 0},
    {"plan_id": "basic", "name": "Basic", "price_idr": 750_000, "monthly_credits": 120_000, "station_quota": 15,
     "max_tier": "high", "is_default": False, "is_free": False, "purchasable": True, "sort": 1},
    {"plan_id": "pro", "name": "Pro", "price_idr": 2_000_000, "monthly_credits": 500_000, "station_quota": 40,
     "max_tier": "extra_high", "is_default": False, "is_free": False, "purchasable": True, "sort": 2},
    # Contract plan; also given to the pre-existing "Seisra Default" organization so live
    # operation keeps running after the migration. Seed numbers, set per contract by superadmin.
    {"plan_id": "institusi", "name": "Institusi", "price_idr": 0, "monthly_credits": 5_000_000, "station_quota": 500,
     "max_tier": "extra_high", "is_default": False, "is_free": False, "purchasable": False, "contact_only": True, "sort": 3},
]


def now():
    return datetime.now(timezone.utc)


def aware(value):
    return value if value is None or value.tzinfo else value.replace(tzinfo=timezone.utc)


# ------------------------------------------------------------------ catalog


def seed_catalog(db):
    """Insert missing plans and catalog rows; never overwrite what superadmin changed."""
    for plan in SEED_PLANS:
        db.plans.update_one({"plan_id": plan["plan_id"]}, {"$setOnInsert": {**plan, "active": True}}, upsert=True)
    db.plans.update_one(
        {"plan_id": "topup"},
        {"$setOnInsert": {"plan_id": "topup", "name": "Top-up", "price_idr_per_10k": TOPUP_PRICE_IDR_PER_10K,
                          "active": True, "sort": 9, "purchasable": False}},
        upsert=True,
    )
    cfg = profiles()
    for stage in cfg["stages"]:
        for tier in cfg["tiers"]:
            db.pricing_catalog.update_one(
                {"stage": stage, "tier": tier},
                {"$setOnInsert": {"stage": stage, "tier": tier, "weight": cfg["weights"][tier],
                                  "status": cfg["default_status"][stage][tier], "version": 1, "updated_at": now()}},
                upsert=True,
            )


def plan_doc(db, plan_id):
    plan = db.plans.find_one({"plan_id": plan_id})
    if plan is None:
        seed_catalog(db)
        plan = db.plans.find_one({"plan_id": plan_id})
    return plan


def public_plan(plan) -> dict:
    keys = ("plan_id", "name", "price_idr", "monthly_credits", "station_quota", "max_tier", "is_free", "purchasable", "contact_only")
    return {k: plan.get(k) for k in keys}


# ------------------------------------------------------------------ subscriptions


def _ledger(db, org_id, period_start, bucket, type_, millicredits, ref=None, kind=None):
    db.credit_ledger.insert_one(
        {"org_id": org_id, "period": period_start, "bucket": bucket, "type": type_,
         "millicredits": int(millicredits), "kind": kind, "ref": ref, "at": now()}
    )


def _event(db, org_id, type_, from_=None, to=None, actor_id=None):
    db.subscription_events.insert_one({"org_id": org_id, "type": type_, "from": from_, "to": to, "actor_id": actor_id, "at": now()})


def subscription(db, org_id):
    """The organization's subscription, rolled forward to the current period if needed."""
    sub = db.subscriptions.find_one({"org_id": org_id})
    if sub is None:
        return None
    period_end = aware(sub["period_end"])
    if now() < period_end:
        return sub
    return _rollover(db, sub)


def _rollover(db, sub):
    org_id = sub["org_id"]
    start = aware(sub["period_start"])
    end = aware(sub["period_end"])
    while end <= now():
        start, end = end, end + PERIOD
    plan_id = sub.get("pending_plan_id") or sub["plan_id"]
    plan = plan_doc(db, plan_id)
    db.subscriptions.update_one(
        {"_id": sub["_id"]},
        {"$set": {"period_start": start, "period_end": end, "plan_id": plan_id, "price_snapshot_idr": plan["price_idr"]},
         "$unset": {"pending_plan_id": ""}},
    )
    _ledger(db, org_id, start, "plan", "grant", plan["monthly_credits"] * MILLI, ref=f"period:{start.date()}")
    if plan_id != sub["plan_id"]:
        _event(db, org_id, "plan_changed", sub["plan_id"], plan_id)
        _enforce_plan_limits(db, org_id, plan)
    _event(db, org_id, "credits_restored")
    return db.subscriptions.find_one({"_id": sub["_id"]})


def _enforce_plan_limits(db, org_id, plan):
    """After a downgrade: keep the oldest stations within quota, and fall back to the default
    pipeline if the current one uses a tier above the new plan."""
    enabled = list(db.org_stations.find({"org_id": org_id, "enabled": True}).sort("added_at", 1))
    for extra in enabled[plan["station_quota"]:]:
        db.org_stations.update_one({"_id": extra["_id"]}, {"$set": {"enabled": False}})
    if enabled[plan["station_quota"]:]:
        services.lane_service.sync_lanes(db)
    profile = active_profile(db, org_id)
    pricing = PricingService(db)
    if profile and not compile_spec(profile["spec"], pricing, "live", plan).get("valid"):
        preset = default_preset()
        save_profile(db, org_id, None, "default", preset_spec(preset), pricing, preset=preset,
                     draft_spec=profile["spec"], reason="reverted_default")


@on_org_created
def provision_org(db, org_id):
    """PRD BR1: a new organization gets the free plan and the default pipeline. Idempotent."""
    seed_catalog(db)
    if db.subscriptions.find_one({"org_id": org_id}) is None:
        plan = plan_doc(db, FREE_PLAN)
        start = now()
        db.subscriptions.insert_one(
            {"org_id": org_id, "plan_id": FREE_PLAN, "period_start": start, "period_end": start + PERIOD,
             "status": "active", "provider": "manual", "price_snapshot_idr": 0, "created_at": start}
        )
        _ledger(db, org_id, start, "plan", "grant", plan["monthly_credits"] * MILLI, ref="signup")
        _event(db, org_id, "created", None, FREE_PLAN)
    ensure_default_profile(db, org_id, PricingService(db))


# ------------------------------------------------------------------ balance and charges


def balance(db, org_id) -> dict:
    """Milli-credit balances: plan credits of the current period and the top-up pool."""
    sub = subscription(db, org_id)
    if sub is None:
        return {"plan_granted": 0, "plan_left": 0, "topup_left": 0, "used": 0, "left": 0, "exhausted": True}
    period = aware(sub["period_start"])
    plan_granted = plan_left = used = 0
    for row in db.credit_ledger.find({"org_id": org_id, "bucket": "plan", "period": period}):
        plan_left += row["millicredits"]
        if row["type"] == "grant":
            plan_granted += row["millicredits"]
        elif row["type"] in ("usage", "reservation", "release"):
            used -= row["millicredits"]
    topup_left = 0
    last_topup = None
    for row in db.credit_ledger.find({"org_id": org_id, "bucket": "topup"}):
        topup_left += row["millicredits"]
        if row["type"] == "topup":
            last_topup = max(filter(None, [last_topup, aware(row["at"])]))
        elif row["type"] in ("usage", "reservation", "release") and aware(row["at"]) >= period:
            used -= row["millicredits"]
    if last_topup is None or now() > last_topup + TOPUP_VALIDITY:
        topup_left = min(topup_left, 0)  # an expired pool keeps only its debt
    left = plan_left + topup_left
    return {
        "plan_granted": plan_granted,
        "plan_left": plan_left,
        "topup_left": topup_left,
        "used": used,
        "left": left,
        "exhausted": left <= 0,
        "period_start": period,
        "period_end": aware(sub["period_end"]),
    }


def charge(db, org_id, millicredits: int, kind: str, ref=None, type_="usage"):
    """Take `millicredits` from plan credits first, then from the top-up pool."""
    if millicredits <= 0:
        return
    bal = balance(db, org_id)
    period = bal.get("period_start")
    from_plan = min(max(bal["plan_left"], 0), millicredits)
    if from_plan:
        _ledger(db, org_id, period, "plan", type_, -from_plan, ref=ref, kind=kind)
    if millicredits - from_plan:
        _ledger(db, org_id, period, "topup", type_, -(millicredits - from_plan), ref=ref, kind=kind)


def refund(db, org_id, millicredits: int, ref=None, kind=None):
    """Give back part of a reservation; it returns to the plan bucket of the current period."""
    if millicredits > 0:
        bal = balance(db, org_id)
        _ledger(db, org_id, bal.get("period_start"), "plan", "release", millicredits, ref=ref, kind=kind)


def stations_used(db, org_id) -> int:
    return db.org_stations.count_documents({"org_id": org_id, "enabled": True})


def org_account_summary(db, org_id) -> dict:
    """plan, credits and pipeline blocks of /user/me and /billing/summary (DESIGN §4.3)."""
    sub = subscription(db, org_id)
    if sub is None:
        provision_org(db, org_id)
        sub = subscription(db, org_id)
    plan = plan_doc(db, sub["plan_id"])
    profile = ensure_default_profile(db, org_id, PricingService(db))
    bal = balance(db, org_id)
    used_stations = stations_used(db, org_id)
    rate = profile["billing_weight"] * used_stations * MILLI  # milli-credits per hour
    exhaust = None
    if rate > 0 and bal["left"] > 0:
        exhaust = now() + timedelta(hours=bal["left"] / rate)
    granted = bal["plan_granted"] or 1
    return {
        "plan": {
            "id": plan["plan_id"],
            "name": plan["name"],
            "price_idr": plan["price_idr"],
            "max_tier": plan["max_tier"],
            "station_quota": plan["station_quota"],
            "stations_used": used_stations,
            "period_start": bal["period_start"],
            "period_end": bal["period_end"],
            "pending_plan_id": sub.get("pending_plan_id"),
            "status": sub.get("status", "active"),
        },
        "credits": {
            "monthly": to_credits(bal["plan_granted"]),
            "topup": to_credits(max(bal["topup_left"], 0)),
            "used": to_credits(bal["used"]),
            "left": to_credits(bal["left"]),
            "used_pct": min(100, round(100 * bal["used"] / granted)),
            "rate_per_hour": to_credits(rate),
            "exhaust_date_estimate": exhaust,
            "exhausted": bal["exhausted"],
        },
        "pipeline": profile_summary(profile),
    }


# ------------------------------------------------------------------ quotes, invoices, providers


class ManualProvider:
    """Invoices are marked paid by superadmin (PRD D2). A gateway provider implements the same three methods."""

    name = "manual"

    def create_invoice(self, db, quote, actor_id=None) -> dict:
        invoice = {
            "number": next_invoice_number(db),
            "org_id": quote["org_id"],
            "quote_id": quote["quote_id"],
            "items": quote["items"],
            "amount_idr": quote["total_idr"],
            "status": "pending",
            "provider": self.name,
            "provider_ref": None,
            "created_by": actor_id,
            "created_at": now(),
        }
        invoice["_id"] = db.invoices.insert_one(invoice).inserted_id
        return invoice

    def get_status(self, db, invoice_id) -> str:
        invoice = db.invoices.find_one({"_id": invoice_id})
        return invoice["status"] if invoice else "void"

    def handle_webhook(self, db, payload, signature):
        raise NotImplementedError("the manual provider has no webhook")


PROVIDERS = {"manual": ManualProvider}


def next_invoice_number(db) -> str:
    """INV-YYYY-000123: one atomic counter per year, so numbers never repeat or skip back."""
    year = now().year
    counter = db.counters.find_one_and_update(
        {"_id": f"invoice:{year}"}, {"$inc": {"seq": 1}}, upsert=True, return_document=ReturnDocument.AFTER
    )
    return f"INV-{year}-{counter['seq']:06d}"


def get_provider():
    import os

    return PROVIDERS[os.getenv("PAYMENT_PROVIDER", "manual")]()


def create_quote(db, org_id, plan_id=None, topup_credits=None) -> dict:
    pricing_version = PricingService(db).catalog_version
    items = []
    if plan_id:
        plan = db.plans.find_one({"plan_id": plan_id, "active": True})
        if plan is None or not plan.get("purchasable"):
            raise ValueError("PLAN_NOT_AVAILABLE")
        current = subscription(db, org_id)
        if current and current["plan_id"] == plan_id:
            raise ValueError("PLAN_ALREADY_ACTIVE")
        items.append({"type": "plan", "plan_id": plan_id, "name": plan["name"], "amount_idr": plan["price_idr"],
                      "monthly_credits": plan["monthly_credits"]})
    if topup_credits:
        if not isinstance(topup_credits, int) or topup_credits <= 0 or topup_credits % 10_000:
            raise ValueError("TOPUP_MULTIPLE_OF_10000")
        price = (db.plans.find_one({"plan_id": "topup"}) or {}).get("price_idr_per_10k", TOPUP_PRICE_IDR_PER_10K)
        items.append({"type": "topup", "credits": topup_credits, "amount_idr": topup_credits // 10_000 * price})
    if not items:
        raise ValueError("EMPTY_QUOTE")
    quote = {
        "quote_id": "q_" + secrets.token_hex(8),
        "org_id": org_id,
        "items": items,
        "total_idr": sum(i["amount_idr"] for i in items),
        "catalog_version": pricing_version,
        "expires_at": now() + QUOTE_TTL,
        "created_at": now(),
    }
    db.quotes.insert_one(dict(quote))
    return quote


def checkout(db, org_id, quote_id, actor_id) -> dict:
    quote = db.quotes.find_one({"quote_id": quote_id, "org_id": org_id})
    if quote is None:
        raise ValueError("NOT_FOUND")
    if aware(quote["expires_at"]) < now():
        raise ValueError("QUOTE_EXPIRED")
    if quote["catalog_version"] != PricingService(db).catalog_version:
        raise ValueError("CATALOG_CHANGED")
    if db.invoices.find_one({"quote_id": quote_id}):
        raise ValueError("DUPLICATE")
    try:  # the unique quote_id index catches a concurrent checkout of the same quote
        invoice = get_provider().create_invoice(db, quote, actor_id)
    except DuplicateKeyError:
        raise ValueError("DUPLICATE")
    if invoice["amount_idr"] == 0:  # switching to the free plan needs no payment
        _settle(db, invoice, "paid", actor_id)
        invoice = db.invoices.find_one({"_id": invoice["_id"]})
    return invoice


def mark_invoice(db, invoice_id, status, actor_id):
    if status not in ("paid", "void"):
        raise ValueError("VALIDATION_ERROR")
    invoice = db.invoices.find_one({"_id": ObjectId(invoice_id)})
    if invoice is None:
        raise ValueError("NOT_FOUND")
    if invoice.get("created_by") is not None and invoice["created_by"] == actor_id:
        raise ValueError("SELF_APPROVAL")  # segregation of duties: the buyer cannot confirm the payment
    _settle(db, invoice, status, actor_id)


def _settle(db, invoice, status, actor_id):
    """pending -> paid/void in one conditional update, so two concurrent calls cannot both grant credits."""
    moved = db.invoices.update_one(
        {"_id": invoice["_id"], "status": "pending"},
        {"$set": {"status": status, "marked_by": actor_id, "marked_at": now()}},
    )
    if moved.modified_count == 0:
        raise ValueError("INVOICE_NOT_PENDING")
    if status == "paid":
        for item in invoice["items"]:
            if item["type"] == "plan":
                _apply_plan(db, invoice["org_id"], item["plan_id"], actor_id)
            elif item["type"] == "topup":
                _apply_topup(db, invoice["org_id"], item["credits"], invoice["number"])


def _apply_plan(db, org_id, plan_id, actor_id):
    """Upgrade (more credits) applies now with a pro-rated grant; a downgrade waits for the next period."""
    sub = subscription(db, org_id)
    old = plan_doc(db, sub["plan_id"])
    new = plan_doc(db, plan_id)
    if new["monthly_credits"] <= old["monthly_credits"] and tier_rank(new["max_tier"]) <= tier_rank(old["max_tier"]):
        db.subscriptions.update_one({"_id": sub["_id"]}, {"$set": {"pending_plan_id": plan_id}})
        _event(db, org_id, "plan_change_scheduled", old["plan_id"], plan_id, actor_id)
        return
    start, end = aware(sub["period_start"]), aware(sub["period_end"])
    remaining = max(0.0, (end - now()) / (end - start))
    extra = round((new["monthly_credits"] - old["monthly_credits"]) * remaining * MILLI)
    db.subscriptions.update_one(
        {"_id": sub["_id"]},
        {"$set": {"plan_id": plan_id, "price_snapshot_idr": new["price_idr"]}, "$unset": {"pending_plan_id": ""}},
    )
    if extra > 0:
        _ledger(db, org_id, start, "plan", "grant", extra, ref=f"upgrade:{plan_id}")
    _event(db, org_id, "plan_changed", old["plan_id"], plan_id, actor_id)


def assign_plan(db, org_id, plan_id, actor_id=None):
    """Superadmin (or a system migration) sets a plan directly, without an invoice: contract
    plans. The new period starts now with the new plan's credits."""
    plan = plan_doc(db, plan_id)
    if plan is None:
        raise ValueError("NOT_FOUND")
    sub = subscription(db, org_id)
    start = now()
    db.subscriptions.update_one(
        {"_id": sub["_id"]},
        {"$set": {"plan_id": plan_id, "period_start": start, "period_end": start + PERIOD,
                  "price_snapshot_idr": plan["price_idr"]}, "$unset": {"pending_plan_id": ""}},
    )
    _ledger(db, org_id, start, "plan", "grant", plan["monthly_credits"] * MILLI, ref=f"assigned:{plan_id}")
    _event(db, org_id, "plan_changed", sub["plan_id"], plan_id, actor_id)
    _enforce_plan_limits(db, org_id, plan)


def _apply_topup(db, org_id, credits, ref):
    bal = balance(db, org_id)
    raw_pool = sum(r["millicredits"] for r in db.credit_ledger.find({"org_id": org_id, "bucket": "topup"}))
    if raw_pool > 0 and bal["topup_left"] <= 0:  # expired credits do not come back with a new top-up
        _ledger(db, org_id, bal.get("period_start"), "topup", "adjustment", -raw_pool, ref="topup-expired")
    _ledger(db, org_id, bal.get("period_start"), "topup", "topup", credits * MILLI, ref=ref)
    _event(db, org_id, "topup", None, credits)
