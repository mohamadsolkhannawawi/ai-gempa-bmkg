"""Plans, subscriptions, the credit ledger, quotes and invoices (PRD §6, DESIGN §4.2, F2.2-F2.7).

Ledger rules: append-only `credit_ledger`, integer milli-credits, two buckets. `plan` credits
belong to one subscription period and do not roll over; `topup` credits form one pool that
expires 12 months after the last top-up. Usage takes plan credits first, then top-up.

Periods (PRD BR10): a purchased plan ("prepaid") covers one 30-day period and is followed by the
plan paid for next, or by the free plan. Free and contract plans continue by themselves."""
import secrets
from datetime import datetime, timedelta, timezone

from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

import services.lane_service  # noqa: F401  (registers the lane sync hook on profile changes)
from services import midtrans
from services.org_service import on_org_created
from services.pipeline_service import ensure_default_profile, active_profile, profile_summary, save_profile, compile_spec
from services.pricing_service import (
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
TOPUP_PRICE_IDR_PER_10K = 75_000  # seed value; superadmin can change it on the topup plan row
TOPUP_STEP = 10_000
TOPUP_MAX = 1_000_000
TOPUP_PACKAGES = [10_000, 50_000, 100_000, 250_000]
UNPAID_TTL = timedelta(hours=25)  # a Snap page nobody used is dead after 24 hours
FREE_PLAN = "free"

# Seed values from PRD §6.2 (reasons: docs/laporan/2026-12-16-keputusan-harga.md). Superadmin edits them in the database (/admin/plans).
SEED_PLANS = [
    {"plan_id": "free", "name": "Gratis", "price_idr": 0, "monthly_credits": 30_000, "station_quota": 5,
     "max_tier": "medium", "is_default": True, "is_free": True, "purchasable": True, "sort": 0},
    {"plan_id": "basic", "name": "Basic", "price_idr": 599_000, "monthly_credits": 120_000, "station_quota": 15,
     "max_tier": "high", "is_default": False, "is_free": False, "purchasable": True, "sort": 1},
    {"plan_id": "pro", "name": "Pro", "price_idr": 1_499_000, "monthly_credits": 500_000, "station_quota": 40,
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


def _auto_renews(sub, plan) -> bool:
    """Free and contract plans continue without a payment. Subscriptions from before `renewal`
    existed were all assigned by superadmin, so a missing value means contract."""
    return bool(plan.get("is_free")) or sub.get("renewal", "contract") == "contract"


def _pending_paid(db, sub) -> bool:
    pending = sub.get("pending_plan_id")
    return bool(pending) and not plan_doc(db, pending).get("is_free")


def next_plan(db, sub) -> dict:
    """The plan that follows the current period, and whether it is already paid for."""
    if sub.get("pending_plan_id"):
        return {"plan": plan_doc(db, sub["pending_plan_id"]), "paid": _pending_paid(db, sub)}
    current = plan_doc(db, sub["plan_id"])
    return {"plan": current if _auto_renews(sub, current) else plan_doc(db, FREE_PLAN), "paid": False}


def _rollover(db, sub):
    org_id = sub["org_id"]
    start = aware(sub["period_start"])
    end = aware(sub["period_end"])
    while end <= now():
        start, end = end, end + PERIOD
    following = next_plan(db, sub)
    plan = following["plan"]
    plan_id = plan["plan_id"]
    renewal = "prepaid" if following["paid"] else "contract" if plan.get("is_free") else sub.get("renewal", "contract")
    # The API and the jobs service can both get here: only the one that moves the period grants credits.
    moved = db.subscriptions.update_one(
        {"_id": sub["_id"], "period_start": sub["period_start"]},
        {"$set": {"period_start": start, "period_end": end, "plan_id": plan_id, "renewal": renewal,
                  "price_snapshot_idr": plan["price_idr"]},
         "$unset": {"pending_plan_id": ""}},
    )
    if moved.modified_count == 0:
        return db.subscriptions.find_one({"_id": sub["_id"]})
    _ledger(db, org_id, start, "plan", "grant", plan["monthly_credits"] * MILLI, ref=f"period:{start.date()}")
    if plan_id != sub["plan_id"]:
        expired = not sub.get("pending_plan_id")
        _event(db, org_id, "plan_expired" if expired else "plan_changed", sub["plan_id"], plan_id)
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
             "status": "active", "provider": "manual", "renewal": "contract", "price_snapshot_idr": 0,
             "created_at": start}
        )
        _ledger(db, org_id, start, "plan", "grant", plan["monthly_credits"] * MILLI, ref="signup")
        _event(db, org_id, "created", None, FREE_PLAN)
    ensure_default_profile(db, org_id, PricingService(db))


# ------------------------------------------------------------------ balance and charges


def accrued(db, org_id) -> int:
    """Milli-credits of live minutes already measured but not yet written to the ledger."""
    return sum(PricingService.charge_minutes(sum((row.get("minutes") or {}).values()))
               for row in db.usage_minutes.find({"org_id": org_id, "charged": False}))


def balance(db, org_id) -> dict:
    """Milli-credit balances: plan credits of the current period and the top-up pool. `left` and
    `used` include the running hour (`accrued`); `available` is everything usable this period."""
    sub = subscription(db, org_id)
    if sub is None:
        return {"plan_granted": 0, "plan_left": 0, "topup_left": 0, "accrued": 0, "available": 0, "used": 0,
                "left": 0, "exhausted": True}
    period = aware(sub["period_start"])
    plan_granted = plan_left = plan_used = topup_used = 0
    for row in db.credit_ledger.find({"org_id": org_id, "bucket": "plan", "period": period}):
        plan_left += row["millicredits"]
        if row["type"] == "grant":
            plan_granted += row["millicredits"]
        elif row["type"] in ("usage", "reservation", "release"):
            plan_used -= row["millicredits"]
    topup_left = 0
    last_topup = None
    for row in db.credit_ledger.find({"org_id": org_id, "bucket": "topup"}):
        topup_left += row["millicredits"]
        if row["type"] == "topup":
            last_topup = max(filter(None, [last_topup, aware(row["at"])]))
        elif row["type"] in ("usage", "reservation", "release") and row["period"] and aware(row["period"]) == period:
            topup_used -= row["millicredits"]
    if last_topup is None or now() > last_topup + TOPUP_VALIDITY:
        topup_left = min(topup_left, 0)  # an expired pool keeps only its debt
    running = accrued(db, org_id)
    left = plan_left + topup_left - running
    return {
        "plan_granted": plan_granted,
        "plan_left": plan_left,
        "topup_left": topup_left,
        "accrued": running,
        "available": plan_granted + max(topup_left + topup_used, 0),
        "used": plan_used + topup_used + running,
        "left": left,
        "exhausted": left <= 0,
        "period_start": period,
        "period_end": aware(sub["period_end"]),
    }


def used_pct(bal) -> int:
    """Share of everything usable this period (plan and top-up); 100 only when nothing is left."""
    if bal["exhausted"]:
        return 100
    return max(0, min(99, 100 * bal["used"] // (bal["available"] or 1)))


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


def reserve(db, org_id, millicredits: int, kind: str, ref) -> bool:
    """Reserve credits for a run. The balance is read again after writing, so two simultaneous
    runs cannot both spend the last credits: the one that overdraws is released."""
    if balance(db, org_id)["left"] < millicredits:
        return False
    charge(db, org_id, millicredits, kind, ref=ref, type_="reservation")
    if balance(db, org_id)["left"] < 0:
        refund(db, org_id, millicredits, ref, kind)
        return False
    return True


def refund(db, org_id, millicredits: int, ref, kind=None):
    """Give back (part of) the reservation `ref`, once, to the buckets and period it came from.
    Top-up credits return first because they were taken last; plan credits of a closed period lapse
    with that period."""
    if millicredits <= 0 or db.credit_ledger.find_one({"org_id": org_id, "ref": ref, "type": "release"}):
        return
    rows = list(db.credit_ledger.find({"org_id": org_id, "ref": ref, "type": "reservation"}))
    for row in sorted(rows, key=lambda r: r["bucket"] != "topup"):
        part = min(-row["millicredits"], millicredits)
        if part > 0:
            _ledger(db, org_id, row["period"], row["bucket"], "release", part, ref=ref, kind=kind)
            millicredits -= part


def settle_run(db, run):
    """Final charge of a Workbench run. A failed run is free; a finished one pays for the waveform
    that was really processed, never more than it reserved. Safe to repeat."""
    reserved = run.get("credits_reserved") or 0
    if run["status"] == "failed" and not run.get("refunded"):
        final = 0
    elif run["status"] == "done" and run.get("processed_station_hours") is not None and not run.get("settled"):
        final = min(reserved, PricingService.charge_weight(run["billing_weight"], run["processed_station_hours"]))
    else:
        return
    refund(db, run["org_id"], reserved - final, run["run_id"], "workbench")
    db.analysis_runs.update_one(
        {"_id": run["_id"]},
        {"$set": {"settled": True, "credits_charged": final, **({"refunded": True} if run["status"] == "failed" else {})}})


def stations_used(db, org_id) -> int:
    return db.org_stations.count_documents({"org_id": org_id, "enabled": True})


def org_account_summary(db, org_id) -> dict:
    """plan, credits and pipeline blocks of /user/me and /billing/summary (DESIGN §4.3)."""
    sub = subscription(db, org_id)
    if sub is None:
        provision_org(db, org_id)
        sub = subscription(db, org_id)
    plan = plan_doc(db, sub["plan_id"])
    pricing = PricingService(db)
    profile = ensure_default_profile(db, org_id, pricing)
    bal = balance(db, org_id)
    used_stations = stations_used(db, org_id)
    degraded = (db.organizations.find_one({"_id": org_id}, {"credits_exhausted": 1}) or {}).get("credits_exhausted")
    # today's catalog weights, like the meter; the fallback pipeline is free
    rate = 0 if degraded or bal["exhausted"] else pricing.charge(profile["spec"], used_stations)
    exhaust = now() + timedelta(hours=bal["left"] / rate) if rate > 0 else None
    following = next_plan(db, sub)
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
            "auto_renew": _auto_renews(sub, plan) and not sub.get("pending_plan_id"),
            "can_renew": plan_action(db, sub, plan) == "renew",
            "next_plan": {"id": following["plan"]["plan_id"], "name": following["plan"]["name"], "paid": following["paid"]},
        },
        "credits": {
            "monthly": to_credits(bal["plan_granted"]),
            "plan_left": to_credits(bal["plan_left"]),
            "topup": to_credits(max(bal["topup_left"], 0)),
            "accrued": to_credits(bal["accrued"]),
            "available": to_credits(bal["available"]),
            "used": to_credits(bal["used"]),
            "left": to_credits(bal["left"]),
            "used_pct": used_pct(bal),
            "rate_per_hour": to_credits(rate),
            "exhaust_date_estimate": exhaust,
            "lasts_period": not bal["exhausted"] and (exhaust is None or exhaust >= bal["period_end"]),
            "exhausted": bal["exhausted"],
        },
        "pipeline": profile_summary(profile),
    }


# ------------------------------------------------------------------ quotes, invoices, providers


class ManualProvider:
    """Invoices are marked paid by superadmin (PRD D2). A gateway provider implements the same three methods."""

    name = "manual"

    def create_invoice(self, db, quote, actor_id=None) -> dict:
        oid = ObjectId()
        invoice = {
            "_id": oid,
            "number": next_invoice_number(db),
            "org_id": quote["org_id"],
            "quote_id": quote["quote_id"],
            "items": quote["items"],
            "amount_idr": quote["total_idr"],
            "status": "pending",
            "provider": self.name,
            "provider_ref": f"seisra-{oid}" if self.name == midtrans.PROVIDER else None,
            "created_by": actor_id,
            "created_at": now(),
            "fulfillment": "tracked",
        }
        invoice["_id"] = db.invoices.insert_one(invoice).inserted_id
        return invoice

    def get_status(self, db, invoice_id) -> str:
        invoice = db.invoices.find_one({"_id": invoice_id})
        return invoice["status"] if invoice else "void"

    def handle_webhook(self, db, payload, signature):
        raise NotImplementedError("the manual provider has no webhook")


class SandboxProvider(ManualProvider):
    name = midtrans.PROVIDER


PROVIDERS = {"manual": ManualProvider, midtrans.PROVIDER: SandboxProvider}


def next_invoice_number(db) -> str:
    """INV-YYYY-000123: one atomic counter per year, so numbers never repeat or skip back."""
    year = now().year
    counter = db.counters.find_one_and_update(
        {"_id": f"invoice:{year}"}, {"$inc": {"seq": 1}}, upsert=True, return_document=ReturnDocument.AFTER
    )
    return f"INV-{year}-{counter['seq']:06d}"


def get_provider(org_id, amount, selected=None):
    import os

    # The server decides the gateway even for older clients that omit the provider.
    if amount > 0 and midtrans.allowed(org_id):
        selected = midtrans.PROVIDER
    name = selected if selected is not None else os.getenv("PAYMENT_PROVIDER", "manual")
    if not isinstance(name, str) or name not in PROVIDERS:
        raise ValueError("VALIDATION_ERROR")
    if name == midtrans.PROVIDER and (not amount or not midtrans.enabled(org_id)):
        raise midtrans.unavailable()
    return PROVIDERS[name]()


def _is_upgrade(old, new) -> bool:
    return new["monthly_credits"] > old["monthly_credits"] or tier_rank(new["max_tier"]) > tier_rank(old["max_tier"])


def plan_action(db, sub, plan) -> str:
    """What buying `plan` means for this organization: current, renew, upgrade, downgrade or unavailable."""
    current = plan_doc(db, sub["plan_id"])
    paid_next = _pending_paid(db, sub)
    if plan["plan_id"] == current["plan_id"]:
        return "current" if _auto_renews(sub, current) or paid_next else "renew"
    if not plan.get("purchasable") or not plan.get("active", True):
        return "unavailable"
    if _is_upgrade(current, plan):
        return "upgrade"
    if paid_next or next_plan(db, sub)["plan"]["plan_id"] == plan["plan_id"]:
        return "unavailable"  # the next period is already decided
    return "downgrade"


def _unused_value(sub, bal) -> int:
    """Rupiah left in a purchased plan: the smaller of the unused time and the unused credits, so
    neither used days nor used credits are paid back. Rounded down to Rp1.000."""
    if sub.get("renewal") != "prepaid" or bal["plan_granted"] <= 0:
        return 0
    start, end = aware(sub["period_start"]), aware(sub["period_end"])
    time_left = max(0, int((end - now()).total_seconds()))
    by_time = sub["price_snapshot_idr"] * time_left // int((end - start).total_seconds())
    by_credits = sub["price_snapshot_idr"] * max(0, bal["plan_left"] - bal["accrued"]) // bal["plan_granted"]
    return min(by_time, by_credits) // 1000 * 1000


def topup_terms(db) -> dict:
    row = plan_doc(db, "topup")
    return {"price_idr_per_step": row.get("price_idr_per_10k", TOPUP_PRICE_IDR_PER_10K), "step": TOPUP_STEP,
            "packages": TOPUP_PACKAGES, "max": TOPUP_MAX, "validity_days": TOPUP_VALIDITY.days}


def create_quote(db, org_id, plan_id=None, topup_credits=None) -> dict:
    pricing_version = PricingService(db).catalog_version
    items = []
    bal = balance(db, org_id)
    after = bal["left"]
    starts_now = False
    if plan_id:
        plan = db.plans.find_one({"plan_id": plan_id, "active": True})
        if plan is None or not plan.get("purchasable"):
            raise ValueError("PLAN_NOT_AVAILABLE")
        sub = subscription(db, org_id)
        action = plan_action(db, sub, plan)
        if action in ("current", "unavailable"):
            raise ValueError("NEXT_PERIOD_ALREADY_PAID" if _pending_paid(db, sub) else "PLAN_ALREADY_ACTIVE")
        starts_now = action == "upgrade"
        start = now() if starts_now else bal["period_end"]
        discount = min(_unused_value(sub, bal), plan["price_idr"]) if starts_now else 0
        items.append({"type": "plan", "plan_id": plan_id, "name": plan["name"], "action": action,
                      "list_price_idr": plan["price_idr"], "discount_idr": discount,
                      "amount_idr": plan["price_idr"] - discount, "monthly_credits": plan["monthly_credits"],
                      "period_start": start, "period_end": start + PERIOD})
        if starts_now:
            after = plan["monthly_credits"] * MILLI + bal["topup_left"]
    if topup_credits:
        if type(topup_credits) is not int or not 0 < topup_credits <= TOPUP_MAX or topup_credits % TOPUP_STEP:
            raise ValueError("TOPUP_MULTIPLE_OF_10000")
        items.append({"type": "topup", "credits": topup_credits,
                      "amount_idr": topup_credits // TOPUP_STEP * topup_terms(db)["price_idr_per_step"],
                      "expires_at": now() + TOPUP_VALIDITY})
        after += topup_credits * MILLI
    if not items:
        raise ValueError("EMPTY_QUOTE")
    quote = {
        "quote_id": "q_" + secrets.token_hex(8),
        "org_id": org_id,
        "items": items,
        "total_idr": sum(i["amount_idr"] for i in items),
        "credits_before": to_credits(bal["left"]),
        "credits_after": to_credits(after) if starts_now or topup_credits else None,
        "catalog_version": pricing_version,
        "expires_at": now() + QUOTE_TTL,
        "created_at": now(),
    }
    db.quotes.insert_one(dict(quote))
    return quote


def _block_second_plan_invoice(db, org_id):
    """One open plan invoice at a time: two would grant the same discount or period twice."""
    for invoice in list(db.invoices.find({"org_id": org_id, "status": "pending", "items.type": "plan"})):
        if invoice.get("provider") == midtrans.PROVIDER and midtrans.enabled(org_id):
            invoice = sync_sandbox(db, invoice)
            old = aware(invoice["created_at"]) < now() - UNPAID_TTL
            if invoice["status"] == "pending" and old and not midtrans.registered(invoice):
                db.invoices.update_one({"_id": invoice["_id"], "status": "pending"},
                                       {"$set": {"status": "void", "marked_at": now(), "void_reason": "unpaid"},
                                        "$unset": {"snap_url": ""}})
                continue
        if invoice["status"] == "pending":
            raise ValueError("PLAN_INVOICE_PENDING")


def checkout(db, org_id, quote_id, actor_id, provider=None) -> dict:
    if not isinstance(quote_id, str):
        raise ValueError("VALIDATION_ERROR")
    quote = db.quotes.find_one({"quote_id": quote_id, "org_id": org_id})
    if quote is None:
        raise ValueError("NOT_FOUND")
    if aware(quote["expires_at"]) < now():
        raise ValueError("QUOTE_EXPIRED")
    if quote["catalog_version"] != PricingService(db).catalog_version:
        raise ValueError("CATALOG_CHANGED")
    if db.invoices.find_one({"quote_id": quote_id}):
        raise ValueError("DUPLICATE")
    plan_item = next((i for i in quote["items"] if i["type"] == "plan"), None)
    if plan_item:
        _block_second_plan_invoice(db, org_id)
        # a payment or a new period since the quote changes what this order means
        if plan_action(db, subscription(db, org_id), plan_doc(db, plan_item["plan_id"])) != plan_item.get("action"):
            raise ValueError("QUOTE_EXPIRED")
    try:  # the unique quote_id index catches a concurrent checkout of the same quote
        invoice = get_provider(org_id, quote["total_idr"], provider).create_invoice(db, quote, actor_id)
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
    if invoice.get("provider") == midtrans.PROVIDER:
        raise ValueError("GATEWAY_MANAGED")
    if invoice.get("created_by") is not None and invoice["created_by"] == actor_id:
        raise ValueError("SELF_APPROVAL")  # segregation of duties: the buyer cannot confirm the payment
    _settle(db, invoice, status, actor_id)


def sync_sandbox(db, invoice):
    if invoice["status"] == "pending":
        status = midtrans.confirmed_status(invoice)
        if status != "pending":
            try:
                _settle(db, invoice, status, None)
            except ValueError as err:
                if str(err) != "INVOICE_NOT_PENDING":
                    raise
    return db.invoices.find_one({"_id": invoice["_id"], "org_id": invoice["org_id"]})


def _settle(db, invoice, status, actor_id):
    """pending -> paid/void in one conditional update, so two concurrent calls cannot both grant credits."""
    moved = db.invoices.update_one(
        {"_id": invoice["_id"], "org_id": invoice["org_id"], "status": "pending"},
        {"$set": {"status": status, "marked_by": actor_id, "marked_at": now()}, "$unset": {"snap_url": ""}},
    )
    if moved.modified_count == 0:
        raise ValueError("INVOICE_NOT_PENDING")
    if status == "paid":
        for item in invoice["items"]:
            if item["type"] == "plan":
                _apply_plan(db, invoice["org_id"], item["plan_id"], actor_id, invoice["number"])
            elif item["type"] == "topup":
                _apply_topup(db, invoice["org_id"], item["credits"], invoice["number"])
        # ledger_reconcile reports paid invoices that never got this mark
        db.invoices.update_one({"_id": invoice["_id"]}, {"$set": {"fulfilled_at": now()}})


def _apply_plan(db, org_id, plan_id, actor_id, ref=None):
    """An upgrade starts a new 30-day period now with the new plan's full credits (the unused value
    of the old plan was taken off the price). A renewal or a smaller plan takes the next period."""
    sub = subscription(db, org_id)
    old = plan_doc(db, sub["plan_id"])
    new = plan_doc(db, plan_id)
    if not _is_upgrade(old, new):
        if _pending_paid(db, sub):  # paid twice for one period: a person has to decide
            db.alerts.insert_one({"type": "plan_paid_twice", "org_id": org_id, "ref": ref, "plan_id": plan_id,
                                  "at": now(), "resolved": False})
            return
        db.subscriptions.update_one({"_id": sub["_id"]}, {"$set": {"pending_plan_id": plan_id}})
        _event(db, org_id, "plan_change_scheduled", old["plan_id"], plan_id, actor_id)
        return
    start = now()
    change = {"$set": {"plan_id": plan_id, "period_start": start, "period_end": start + PERIOD,
                       "renewal": "prepaid", "price_snapshot_idr": new["price_idr"]}}
    if not _pending_paid(db, sub):  # a next period that is already paid for stays
        change["$unset"] = {"pending_plan_id": ""}
    db.subscriptions.update_one({"_id": sub["_id"]}, change)
    _ledger(db, org_id, start, "plan", "grant", new["monthly_credits"] * MILLI, ref=f"upgrade:{ref or plan_id}")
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
        {"$set": {"plan_id": plan_id, "period_start": start, "period_end": start + PERIOD, "renewal": "contract",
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
