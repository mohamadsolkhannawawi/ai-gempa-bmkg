"""Purchased periods, upgrades, reservations and the balance shown to the user (PRD BR7, BR10-BR12)."""
from datetime import timedelta

import pytest

from conftest import db, make_org, member
from services import billing_service as billing
from services import midtrans
from services.pricing_service import MILLI


def buy(org, pay=True, **what):
    quote = billing.create_quote(db, org["_id"], **what)
    invoice = billing.checkout(db, org["_id"], quote["quote_id"], "buyer")
    if pay and invoice["status"] == "pending":
        billing.mark_invoice(db, invoice["_id"], "paid", "superadmin")
    return quote, invoice


def sub(org):
    return billing.subscription(db, org["_id"])


def shift(org, **delta):
    """Move the organization's current period (and its ledger rows) into the past."""
    s = db.subscriptions.find_one({"org_id": org["_id"]})
    start, end = s["period_start"] - timedelta(**delta), s["period_end"] - timedelta(**delta)
    db.subscriptions.update_one({"_id": s["_id"]}, {"$set": {"period_start": start, "period_end": end}})
    db.credit_ledger.update_many({"org_id": org["_id"], "period": s["period_start"]}, {"$set": {"period": start}})


def price(plan_id):
    return billing.plan_doc(db, plan_id)["price_idr"]


def test_a_paid_plan_ends_after_the_period_that_was_paid():
    org = make_org()
    buy(org, plan_id="basic")
    plan = billing.org_account_summary(db, org["_id"])["plan"]
    assert (plan["auto_renew"], plan["can_renew"]) == (False, True)
    assert plan["next_plan"] == {"id": "free", "name": "Gratis", "paid": False}
    shift(org, days=31)
    assert sub(org)["plan_id"] == "free"
    assert billing.balance(db, org["_id"])["plan_left"] == 30_000 * MILLI
    assert db.subscription_events.count_documents({"type": "plan_expired"}) == 1


def test_a_renewal_pays_for_exactly_one_more_period():
    org = make_org()
    buy(org, plan_id="basic")
    quote, _ = buy(org, plan_id="basic")
    item = quote["items"][0]
    assert item["action"] == "renew" and item["amount_idr"] == price("basic") and quote["credits_after"] is None
    assert billing.org_account_summary(db, org["_id"])["plan"]["next_plan"]["paid"] is True
    with pytest.raises(ValueError, match="NEXT_PERIOD_ALREADY_PAID"):
        billing.create_quote(db, org["_id"], plan_id="basic")
    shift(org, days=31)
    assert sub(org)["plan_id"] == "basic"
    assert billing.balance(db, org["_id"])["plan_left"] == 120_000 * MILLI
    shift(org, days=31)
    assert sub(org)["plan_id"] == "free"


def test_contract_and_free_plans_continue_without_payment():
    org = make_org()
    shift(org, days=31)
    assert sub(org)["plan_id"] == "free"
    billing.assign_plan(db, org["_id"], "pro")
    db.subscriptions.update_one({"org_id": org["_id"]}, {"$unset": {"renewal": ""}})  # stored before this rule
    shift(org, days=31)
    assert sub(org)["plan_id"] == "pro"
    assert billing.org_account_summary(db, org["_id"])["plan"]["auto_renew"] is True


def test_upgrade_takes_the_unused_value_off_the_price():
    org = make_org()
    buy(org, plan_id="basic")
    shift(org, days=15)
    item = billing.create_quote(db, org["_id"], plan_id="pro")["items"][0]
    half = price("basic") // 2
    assert half - 2000 <= item["discount_idr"] <= half
    assert item["amount_idr"] == price("pro") - item["discount_idr"]
    # credits already used are not paid back, even when most of the period is left
    billing.charge(db, org["_id"], 108_000 * MILLI, "live")
    assert billing.create_quote(db, org["_id"], plan_id="pro")["items"][0]["discount_idr"] == price("basic") // 10 // 1000 * 1000


def test_upgrade_starts_now_and_keeps_topup_and_a_paid_next_period():
    org = make_org()
    buy(org, plan_id="basic")
    buy(org, plan_id="basic")  # renewal
    buy(org, topup_credits=10_000)
    quote, _ = buy(org, plan_id="pro")
    bal = billing.balance(db, org["_id"])
    assert bal["left"] == 510_000 * MILLI == quote["credits_after"] * MILLI
    assert sub(org)["pending_plan_id"] == "basic"
    assert bal["period_end"] - billing.now() > timedelta(days=29)


def test_contract_plan_gives_no_discount():
    org = make_org()
    billing.assign_plan(db, org["_id"], "basic")
    assert billing.create_quote(db, org["_id"], plan_id="pro")["items"][0]["discount_idr"] == 0


def test_rollover_grants_once_when_two_services_race():
    org = make_org()
    shift(org, days=31)
    stale = db.subscriptions.find_one({"org_id": org["_id"]})
    billing._rollover(db, stale)
    billing._rollover(db, stale)
    assert billing.balance(db, org["_id"])["plan_left"] == 30_000 * MILLI


def test_only_one_open_plan_invoice():
    org = make_org()
    buy(org, pay=False, plan_id="basic")
    quote = billing.create_quote(db, org["_id"], plan_id="pro")
    with pytest.raises(ValueError, match="PLAN_INVOICE_PENDING"):
        billing.checkout(db, org["_id"], quote["quote_id"], "buyer")
    buy(org, topup_credits=10_000)  # a top-up is independent


def test_quote_is_void_after_the_plan_changed():
    org = make_org()
    old = billing.create_quote(db, org["_id"], plan_id="basic")
    buy(org, plan_id="basic")
    with pytest.raises(ValueError, match="QUOTE_EXPIRED"):
        billing.checkout(db, org["_id"], old["quote_id"], "buyer")


@pytest.mark.parametrize(("hours", "registered", "blocked"), [(30, False, False), (30, True, True), (1, False, True)])
def test_abandoned_sandbox_invoice_stops_blocking_only_when_it_cannot_be_paid(monkeypatch, hours, registered, blocked):
    org = make_org()
    monkeypatch.setattr(midtrans, "allowed", lambda org_id: True)
    monkeypatch.setattr(midtrans, "enabled", lambda org_id: True)
    monkeypatch.setattr(midtrans, "confirmed_status", lambda invoice: "pending")
    monkeypatch.setattr(midtrans, "registered", lambda invoice: registered)
    _, first = buy(org, pay=False, plan_id="basic")
    db.invoices.update_one({"_id": first["_id"]}, {"$set": {"created_at": billing.now() - timedelta(hours=hours)}})
    if blocked:
        with pytest.raises(ValueError, match="PLAN_INVOICE_PENDING"):
            buy(org, pay=False, plan_id="basic")
    else:
        buy(org, pay=False, plan_id="basic")
    assert db.invoices.find_one({"_id": first["_id"]})["status"] == ("pending" if blocked else "void")


def test_refund_returns_to_the_buckets_it_came_from_once():
    org = make_org()
    billing._apply_topup(db, org["_id"], 10_000, "t")
    assert billing.reserve(db, org["_id"], 35_000 * MILLI, "workbench", "run_1")
    billing.refund(db, org["_id"], 8_000 * MILLI, "run_1", "workbench")
    billing.refund(db, org["_id"], 8_000 * MILLI, "run_1", "workbench")
    bal = billing.balance(db, org["_id"])
    assert bal["topup_left"] == 10_000 * MILLI and bal["plan_left"] == 3_000 * MILLI
    assert bal["used"] == 27_000 * MILLI


def test_plan_credits_of_a_closed_period_do_not_come_back():
    org = make_org()
    billing.reserve(db, org["_id"], 1_000 * MILLI, "workbench", "run_1")
    shift(org, days=31)
    billing.refund(db, org["_id"], 1_000 * MILLI, "run_1", "workbench")
    bal = billing.balance(db, org["_id"])
    assert bal["plan_left"] == 30_000 * MILLI and bal["used"] == 0


def test_reservation_that_would_overdraw_is_released(monkeypatch):
    org = make_org()
    real = billing.charge

    def race(db_, org_id, amount, kind, ref=None, type_="usage"):
        real(db_, org_id, amount, kind, ref=ref, type_=type_)
        real(db_, org_id, 25_000 * MILLI, "workbench", ref="other", type_="reservation")

    monkeypatch.setattr(billing, "charge", race)
    assert billing.reserve(db, org["_id"], 20_000 * MILLI, "workbench", "run_1") is False
    assert billing.balance(db, org["_id"])["left"] == 5_000 * MILLI


def test_finished_run_pays_for_processed_waveform_only():
    from jobs.run import settle_runs

    org = make_org()
    for run_id, hours, expected in (("run_half", 1.0, 8), ("run_more", 9.0, 16), ("run_none", 0.0, 0)):
        billing.reserve(db, org["_id"], 16 * MILLI, "workbench", run_id)
        db.analysis_runs.insert_one({"run_id": run_id, "org_id": org["_id"], "status": "done", "billing_weight": 8,
                                     "credits_reserved": 16 * MILLI, "processed_station_hours": hours})
        settle_runs(db)
        settle_runs(db)
        assert db.analysis_runs.find_one({"run_id": run_id})["credits_charged"] == expected * MILLI
    assert billing.balance(db, org["_id"])["used"] == 24 * MILLI


def test_run_lost_with_its_runner_is_refunded():
    from jobs.run import settle_runs

    org = make_org()
    billing.reserve(db, org["_id"], 16 * MILLI, "workbench", "run_1")
    db.analysis_runs.insert_one({"run_id": "run_1", "org_id": org["_id"], "status": "running", "credits_reserved": 16 * MILLI,
                                 "started_at": billing.now() - timedelta(hours=7)})
    settle_runs(db)
    assert db.analysis_runs.find_one({"run_id": "run_1"})["status"] == "failed"
    assert billing.balance(db, org["_id"])["used"] == 0


def test_used_share_counts_topup_credits():
    org = make_org()
    billing._apply_topup(db, org["_id"], 90_000, "t")
    billing.charge(db, org["_id"], 31_000 * MILLI, "live")
    credits = billing.org_account_summary(db, org["_id"])["credits"]
    assert credits["used_pct"] == 25 and credits["available"] == 120_000
    assert (credits["plan_left"], credits["topup"], credits["left"]) == (0, 89_000, 89_000)


def test_plans_and_topup_terms(client):
    org = make_org()
    headers = member(client, org, "adm", "org_admin")
    plans = {p["plan_id"]: p["action"] for p in client.get("/api/v1/billing/plans", headers=headers).json()["data"]}
    assert plans == {"free": "current", "basic": "upgrade", "pro": "upgrade", "institusi": "unavailable"}
    terms = client.get("/api/v1/billing/topup", headers=headers).json()["data"]
    assert all(p % terms["step"] == 0 and p <= terms["max"] for p in terms["packages"])
    for wrong in (True, 1_010_000, -10_000):
        res = client.post("/api/v1/billing/quote", json={"topup_credits": wrong}, headers=headers)
        assert res.json()["code"] == "TOPUP_MULTIPLE_OF_10000"


def test_price_update_leaves_superadmin_prices_alone():
    from scripts.update_prices_2026_12 import update

    billing.seed_catalog(db)
    db.plans.update_one({"plan_id": "basic"}, {"$set": {"price_idr": 750_000}})
    db.plans.update_one({"plan_id": "pro"}, {"$set": {"price_idr": 1_800_000}})
    assert update(db) == ["basic.price_idr: 750000 -> 599000"]
    assert (price("basic"), price("pro")) == (599_000, 1_800_000)
    assert update(db) == []
