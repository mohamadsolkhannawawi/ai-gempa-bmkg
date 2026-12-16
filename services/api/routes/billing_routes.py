"""Plan & credits for organizations, and the superadmin catalog (DESIGN §4.2-§4.3)."""
from datetime import datetime, timedelta, timezone

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, Body, Depends, Request

from auth import ADMIN_ROLES, get_current_user, require_role
from configuration.database import get_db
from services import billing_service, midtrans
from services.lane_service import sync_lanes
from services.org_service import create_org
from services.pricing_service import profiles, tiers, to_credits
from utils import audit
from utils.errors import ApiError, forbidden, not_found, validation
from utils.util import get_response

router = APIRouter(prefix="/api/v1/billing", tags=["billing"])
admin_router = APIRouter(prefix="/api/v1/admin", tags=["admin"])

ERRORS = {
    "NOT_FOUND": (404, "Data tidak ditemukan"),
    "QUOTE_EXPIRED": (409, "Penawaran sudah kedaluwarsa, buat ulang"),
    "CATALOG_CHANGED": (409, "Katalog harga berubah, buat penawaran baru"),
    "DUPLICATE": (409, "Penawaran ini sudah dibuatkan invoice"),
    "PLAN_NOT_AVAILABLE": (400, "Plan tidak tersedia untuk dibeli"),
    "PLAN_ALREADY_ACTIVE": (400, "Plan ini sudah aktif"),
    "NEXT_PERIOD_ALREADY_PAID": (409, "Paket untuk periode berikutnya sudah dibayar"),
    "PLAN_INVOICE_PENDING": (409, "Masih ada invoice paket yang belum selesai. Selesaikan pembayarannya di halaman Invoice."),
    "TOPUP_MULTIPLE_OF_10000": (400, "Top-up harus kelipatan 10.000 kredit, maksimal 1.000.000 kredit"),
    "EMPTY_QUOTE": (400, "Pilih plan atau jumlah top-up"),
    "INVOICE_NOT_PENDING": (409, "Invoice sudah diproses"),
    "SELF_APPROVAL": (403, "Invoice tidak boleh ditandai oleh akun yang membuatnya"),
    "GATEWAY_MANAGED": (409, "Status invoice ini dikonfirmasi oleh Midtrans Sandbox"),
    "VALIDATION_ERROR": (400, "Data tidak valid"),
}


def _raise(err: ValueError):
    code = str(err)
    status, message = ERRORS.get(code, (400, code))
    raise ApiError(status, code, message)


def _org_id(user):
    if not user.get("org_id"):
        raise forbidden("Akun ini belum terhubung ke organisasi")
    return user["org_id"]


def _oid(value):
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        raise validation("id tidak valid")


def _invoice(doc):
    return {**{k: v for k, v in doc.items() if k not in ("_id", "org_id", "marked_by", "created_by", "snap_url", "fulfillment")},
            "_id": str(doc["_id"]), "org_id": str(doc["org_id"])}


@router.get("/summary")
def summary(user: dict = Depends(get_current_user)):
    return get_response(True, "ok", billing_service.org_account_summary(get_db(), _org_id(user)))


@router.get("/plans")
def plans(user: dict = Depends(get_current_user)):
    """Plans on offer; `action` says what buying each one means for the caller's organization."""
    db = get_db()
    sub = billing_service.subscription(db, user["org_id"]) if user.get("org_id") else None
    rows = db.plans.find({"active": True, "plan_id": {"$ne": "topup"}}).sort("sort", 1)
    return get_response(True, "ok", [
        {**billing_service.public_plan(p), "action": billing_service.plan_action(db, sub, p) if sub else "unavailable"}
        for p in rows])


@router.get("/topup")
def topup(user: dict = Depends(get_current_user)):
    return get_response(True, "ok", billing_service.topup_terms(get_db()))


@router.get("/usage")
def usage(days: int = 30, user: dict = Depends(get_current_user)):
    """Daily credit usage split into live and Workbench."""
    days = max(1, min(days, 90))
    since = datetime.now(timezone.utc) - timedelta(days=days)
    series = {}
    for row in get_db().credit_ledger.find(
        {"org_id": _org_id(user), "type": {"$in": ["usage", "reservation", "release"]}, "at": {"$gte": since}}
    ):
        day = row["at"].strftime("%Y-%m-%d")
        bucket = series.setdefault(day, {"date": day, "live": 0, "workbench": 0})
        bucket["live" if row.get("kind") == "live" else "workbench"] -= row["millicredits"]
    out = [{**b, "live": to_credits(b["live"]), "workbench": to_credits(b["workbench"])} for b in series.values()]
    return get_response(True, "ok", sorted(out, key=lambda b: b["date"]))


@router.post("/quote")
def quote(body: dict = Body(...), user: dict = Depends(require_role("org_admin"))):
    try:
        q = billing_service.create_quote(get_db(), _org_id(user), body.get("plan_id"), body.get("topup_credits"))
    except ValueError as err:
        _raise(err)
    q.pop("_id", None)
    if q["total_idr"] > 0 and midtrans.allowed(q["org_id"]):
        q["sandbox"] = "ready" if midtrans.enabled(q["org_id"]) else "unconfigured"
    q["org_id"] = str(q["org_id"])
    return get_response(True, "ok", q)


@router.post("/checkout")
def checkout(request: Request, body: dict = Body(...), user: dict = Depends(require_role("org_admin"))):
    db = get_db()
    try:
        invoice = billing_service.checkout(db, _org_id(user), body.get("quote_id"), user["_id"], body.get("provider"))
    except ValueError as err:
        audit.record(db, request, user, "billing.checkout", "quote", body.get("quote_id"), "failure", {"code": str(err)})
        _raise(err)
    audit.record(db, request, user, "billing.checkout", "invoice", invoice["_id"], detail={
        "number": invoice["number"], "provider": invoice["provider"], "amount_idr": invoice["amount_idr"],
        "items": [i["type"] for i in invoice["items"]]})
    return get_response(True, "invoice dibuat", _invoice(invoice))


@router.get("/invoices")
def invoices(user: dict = Depends(require_role(*ADMIN_ROLES))):
    query = {} if user.get("role") == "superadmin" else {"org_id": _org_id(user)}
    rows = get_db().invoices.find(query).sort("created_at", -1).limit(200)
    return get_response(True, "ok", [_invoice(i) for i in rows])


@router.post("/invoices/{invoice_id}/mark")
def mark_invoice(request: Request, invoice_id: str, body: dict = Body(...), user: dict = Depends(require_role("superadmin"))):
    db = get_db()
    oid = _oid(invoice_id)
    org_id = (db.invoices.find_one({"_id": oid}, {"org_id": 1}) or {}).get("org_id")
    try:
        billing_service.mark_invoice(db, oid, body.get("status"), user["_id"])
    except ValueError as err:
        audit.record(db, request, user, "billing.invoice_mark", "invoice", oid, "failure",
                     {"status": body.get("status"), "code": str(err)}, org_id=org_id)
        _raise(err)
    audit.record(db, request, user, "billing.invoice_mark", "invoice", oid, detail={"status": body.get("status")}, org_id=org_id)
    return get_response(True, "invoice diperbarui", None)


@router.get("/notifications")
def notifications(user: dict = Depends(get_current_user)):
    """Credit notifications of the current period (80%, exhausted, fallback on/off) not yet read by this user."""
    db = get_db()
    org_id = _org_id(user)
    rows = list(db.notifications.find({"org_id": org_id, "read_by": {"$ne": user["_id"]}}).sort("at", -1).limit(20))
    return get_response(True, "ok", [{"_id": str(n["_id"]), "type": n["type"], "at": n["at"]} for n in rows])


@router.post("/notifications/{notification_id}/read")
def read_notification(notification_id: str, user: dict = Depends(get_current_user)):
    get_db().notifications.update_one({"_id": _oid(notification_id), "org_id": _org_id(user)},
                                      {"$addToSet": {"read_by": user["_id"]}})
    return get_response(True, "ok", None)


@router.post("/invoices/{invoice_id}/pay")
def pay(request: Request, invoice_id: str, user: dict = Depends(require_role("org_admin"))):
    db = get_db()
    doc = midtrans.invoice_for(db, _oid(invoice_id), _org_id(user))
    url = midtrans.redirect(db, doc)
    audit.record(db, request, user, "billing.snap", "invoice", doc["_id"])
    return get_response(True, "ok", {"redirect_url": url})


def _sync(db, request, user, doc):
    result = billing_service.sync_sandbox(db, doc)
    audit.record(db, request, user, "billing.midtrans", "invoice", doc["_id"], org_id=doc["org_id"],
                 detail={"status": result["status"], "source": "refresh" if user else "notification"})
    return result


@router.post("/invoices/{invoice_id}/sync")
def sync_payment(request: Request, invoice_id: str, user: dict = Depends(require_role("org_admin"))):
    db = get_db()
    doc = midtrans.invoice_for(db, _oid(invoice_id), _org_id(user))
    return get_response(True, "ok", _invoice(_sync(db, request, user, doc)))


@router.post("/webhook/midtrans")
def webhook(request: Request, body: dict = Body(...)):
    db = get_db()
    doc = midtrans.notification_invoice(db, body)
    _sync(db, request, None, doc)
    return get_response(True, "ok", None)


# ------------------------------------------------------------------ superadmin catalog


@admin_router.get("/orgs")
def list_orgs(user: dict = Depends(require_role("superadmin"))):
    db = get_db()
    out = []
    for org in db.organizations.find().sort("created_at", -1):
        sub = db.subscriptions.find_one({"org_id": org["_id"]}) or {}
        out.append({"_id": str(org["_id"]), "name": org["name"], "slug": org["slug"], "status": org.get("status"),
                    "plan_id": sub.get("plan_id"), "members": db.user.count_documents({"org_id": org["_id"]})})
    return get_response(True, "ok", out)


@admin_router.post("/orgs")
def add_org(request: Request, body: dict = Body(...), user: dict = Depends(require_role("superadmin"))):
    name = str(body.get("name", "")).strip()
    if not 2 <= len(name) <= 120:
        raise validation("Nama organisasi 2-120 karakter")
    org = create_org(get_db(), name)
    audit.record(get_db(), request, user, "admin.org_create", "organization", org["_id"], detail={"name": name}, org_id=org["_id"])
    return get_response(True, "organisasi dibuat", {"_id": str(org["_id"]), "slug": org["slug"]})


@admin_router.put("/orgs/{org_id}")
def update_org(request: Request, org_id: str, body: dict = Body(...), user: dict = Depends(require_role("superadmin"))):
    """Freeze/unfreeze an organization, or assign a contract plan without an invoice."""
    db = get_db()
    oid = _oid(org_id)
    org = db.organizations.find_one({"_id": oid})
    if org is None:
        raise not_found("Organisasi tidak ditemukan")
    plan_before = (db.subscriptions.find_one({"org_id": oid}) or {}).get("plan_id")
    if "status" in body:
        if body["status"] not in ("active", "frozen"):
            raise validation("status harus active atau frozen")
        db.organizations.update_one({"_id": oid}, {"$set": {"status": body["status"]}})
        sync_lanes(db)
    if "plan_id" in body:
        try:
            billing_service.assign_plan(db, oid, body["plan_id"], user["_id"])
        except ValueError as err:
            _raise(err)
    audit.record(db, request, user, "admin.org_update", "organization", oid,
                 detail={k: body[k] for k in ("status", "plan_id") if k in body}
                 | {"changed": {k: {"from": before, "to": body[k]}
                                for k, before in (("status", org.get("status")), ("plan_id", plan_before)) if k in body}},
                 org_id=oid)
    return get_response(True, "organisasi diperbarui", None)


@admin_router.get("/plans")
def admin_plans(user: dict = Depends(require_role("superadmin"))):
    rows = get_db().plans.find().sort("sort", 1)
    return get_response(True, "ok", [{k: v for k, v in p.items() if k != "_id"} for p in rows])


@admin_router.put("/plans/{plan_id}")
def admin_update_plan(request: Request, plan_id: str, body: dict = Body(...), user: dict = Depends(require_role("superadmin"))):
    update = {}
    for key in ("price_idr", "monthly_credits", "station_quota", "price_idr_per_10k"):
        if key in body:
            if not isinstance(body[key], int) or body[key] < 0:
                raise validation(f"{key} harus bilangan bulat ≥ 0")
            update[key] = body[key]
    if "max_tier" in body:
        if body["max_tier"] not in tiers():
            raise validation("max_tier tidak dikenal")
        update["max_tier"] = body["max_tier"]
    for key in ("name",):
        if key in body:
            update[key] = str(body[key]).strip()
    for key in ("active", "purchasable"):
        if key in body:
            update[key] = bool(body[key])
    if not update:
        raise validation("Tidak ada perubahan")
    before = get_db().plans.find_one_and_update({"plan_id": plan_id}, {"$set": update})
    if before is None:
        raise not_found("Plan tidak ditemukan")
    audit.record(get_db(), request, user, "admin.plan_update", "plan", plan_id,
                 detail={**update, "changed": {k: {"from": before.get(k), "to": v} for k, v in update.items()}})
    return get_response(True, "plan diperbarui", None)


@admin_router.get("/catalog")
def admin_catalog(user: dict = Depends(require_role("superadmin"))):
    rows = get_db().pricing_catalog.find().sort([("stage", 1), ("tier", 1)])
    return get_response(True, "ok", [{k: v for k, v in r.items() if k != "_id"} for r in rows])


@admin_router.put("/catalog/{stage}/{tier}")
def admin_update_catalog(request: Request, stage: str, tier: str, body: dict = Body(...), user: dict = Depends(require_role("superadmin"))):
    """Weight or status change bumps the catalog version, which invalidates open quotes."""
    db = get_db()
    if stage not in profiles()["stages"] or tier not in tiers():
        raise not_found("Fase/tier tidak dikenal")
    update = {}
    if "weight" in body:
        if not isinstance(body["weight"], int) or body["weight"] < 1:
            raise validation("weight harus bilangan bulat ≥ 1")
        update["weight"] = body["weight"]
    if "status" in body:
        if body["status"] not in ("available", "preview", "planned"):
            raise validation("status harus available, preview, atau planned")
        if body["status"] == "available" and not db.model_registry.find_one({"stage": stage, "tier": tier, "status": "available"}):
            raise ApiError(409, "MODEL_CARD_REQUIRED", "Daftarkan model card yang lulus benchmark sebelum status Tersedia")
        update["status"] = body["status"]
    if not update:
        raise validation("Tidak ada perubahan")
    version = max([r.get("version", 1) for r in db.pricing_catalog.find()] or [1]) + 1
    update.update({"version": version, "updated_by": user["_id"], "updated_at": datetime.now(timezone.utc)})
    db.pricing_catalog.update_one({"stage": stage, "tier": tier}, {"$set": update})
    audit.record(db, request, user, "admin.catalog_update", "pricing_catalog", f"{stage}/{tier}",
                 detail={k: update[k] for k in ("weight", "status", "version") if k in update})
    return get_response(True, "katalog diperbarui", {"version": version})


@admin_router.get("/alerts")
def admin_alerts(resolved: bool = False, user: dict = Depends(require_role("superadmin"))):
    """Compliance mismatches and ledger anomalies found by the jobs service."""
    rows = get_db().alerts.find({"resolved": resolved}).sort("at", -1).limit(200)
    return get_response(True, "ok", [{k: (str(v) if isinstance(v, ObjectId) else v) for k, v in r.items()} for r in rows])


@admin_router.put("/alerts/{alert_id}")
def resolve_alert(request: Request, alert_id: str, user: dict = Depends(require_role("superadmin"))):
    db = get_db()
    db.alerts.update_one({"_id": _oid(alert_id)}, {"$set": {"resolved": True, "resolved_by": user["_id"]}})
    audit.record(db, request, user, "admin.alert_resolve", "alert", alert_id)
    return get_response(True, "alert ditandai selesai", None)


@admin_router.get("/models")
def admin_models(user: dict = Depends(require_role("superadmin"))):
    rows = get_db().model_registry.find().sort("released_at", -1)
    return get_response(True, "ok", [{**{k: v for k, v in r.items() if k != "_id"}, "_id": str(r["_id"])} for r in rows])


@admin_router.post("/models")
def admin_add_model(request: Request, body: dict = Body(...), user: dict = Depends(require_role("superadmin"))):
    """Register a model card (DESIGN §5.3). Promotion to `available` happens on the catalog row."""
    if body.get("stage") not in profiles()["stages"] or body.get("tier") not in tiers():
        raise validation("stage/tier tidak dikenal")
    if not body.get("model_id") or not body.get("version") or not isinstance(body.get("metrics"), dict):
        raise validation("model_id, version, dan metrics wajib diisi")
    if body.get("status") not in ("available", "preview"):
        raise validation("status model harus available atau preview")
    card = {k: body.get(k) for k in ("stage", "tier", "model_id", "version", "metrics", "benchmark_version", "status")}
    card["released_at"] = datetime.now(timezone.utc)
    card["registered_by"] = user["_id"]
    db = get_db()
    card_id = db.model_registry.insert_one(card).inserted_id
    audit.record(db, request, user, "admin.model_register", "model_card", card_id,
                 detail={k: card[k] for k in ("stage", "tier", "model_id", "version", "status")})
    return get_response(True, "model card disimpan", {"_id": str(card_id)})


# ------------------------------------------------------------------ audit log (read only)


def _audit_item(doc) -> dict:
    out = {k: doc.get(k) for k in audit.HASHED + ("hash",)}
    out["_id"] = str(doc["_id"])
    out["at"] = billing_service.aware(doc["at"]).isoformat()
    for key in ("actor_id", "org_id"):
        out[key] = str(out[key]) if out[key] is not None else None
    return out


@admin_router.get("/audit")
def audit_log(limit: int = 50, before: str | None = None, action: str | None = None,
                    user: dict = Depends(require_role(*ADMIN_ROLES))):
    """Newest first. superadmin sees every organization, org_admin only their own."""
    query = {} if user.get("role") == "superadmin" else {"org_id": _org_id(user)}
    if action:
        query["action"] = action
    if before:
        try:
            query["at"] = {"$lt": datetime.fromisoformat(before.replace("Z", "+00:00"))}
        except ValueError:
            raise validation("before harus waktu ISO 8601")
    limit = max(1, min(limit, 200))
    rows = [_audit_item(d) for d in get_db().audit_log.find(query).sort([("at", -1), ("seq", -1)]).limit(limit)]
    next_before = rows[-1]["at"] if len(rows) == limit else None
    return get_response(True, "ok", {"items": rows, "next_before": next_before})


@admin_router.get("/audit/verify")
def audit_verify(user: dict = Depends(require_role("superadmin"))):
    """Recompute the whole hash chain (utils.audit.verify_chain). The chain spans every
    organization, so only superadmin may check it."""
    db = get_db()
    broken = audit.verify_chain(db)
    return get_response(True, "ok", {
        "intact": broken is None,
        "broken_seq": broken,
        "entries": db.audit_log.count_documents({}),
        "checked_at": datetime.now(timezone.utc).isoformat(),
    })
