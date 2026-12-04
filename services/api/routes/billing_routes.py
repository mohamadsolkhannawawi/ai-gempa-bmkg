"""Plan & credits for organizations, and the superadmin catalog (DESIGN §4.2-§4.3)."""
from datetime import datetime, timedelta, timezone

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, Body, Depends

from auth import ADMIN_ROLES, get_current_user, require_role
from configuration.database import get_db
from services import billing_service
from services.lane_service import sync_lanes
from services.org_service import create_org
from services.pricing_service import profiles, tiers, to_credits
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
    "TOPUP_MULTIPLE_OF_10000": (400, "Top-up harus kelipatan 10.000 kredit"),
    "EMPTY_QUOTE": (400, "Pilih plan atau jumlah top-up"),
    "INVOICE_NOT_PENDING": (409, "Invoice sudah diproses"),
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
    return {**{k: v for k, v in doc.items() if k not in ("_id", "org_id", "marked_by")},
            "_id": str(doc["_id"]), "org_id": str(doc["org_id"])}


@router.get("/summary")
async def summary(user: dict = Depends(get_current_user)):
    return get_response(True, "ok", billing_service.org_account_summary(get_db(), _org_id(user)))


@router.get("/plans")
async def plans(user: dict = Depends(get_current_user)):
    rows = get_db().plans.find({"active": True, "plan_id": {"$ne": "topup"}}).sort("sort", 1)
    return get_response(True, "ok", [billing_service.public_plan(p) for p in rows])


@router.get("/usage")
async def usage(days: int = 30, user: dict = Depends(get_current_user)):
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
async def quote(body: dict = Body(...), user: dict = Depends(require_role(*ADMIN_ROLES))):
    try:
        q = billing_service.create_quote(get_db(), _org_id(user), body.get("plan_id"), body.get("topup_credits"))
    except ValueError as err:
        _raise(err)
    q.pop("_id", None)
    q["org_id"] = str(q["org_id"])
    return get_response(True, "ok", q)


@router.post("/checkout")
async def checkout(body: dict = Body(...), user: dict = Depends(require_role(*ADMIN_ROLES))):
    try:
        invoice = billing_service.checkout(get_db(), _org_id(user), body.get("quote_id"), user["_id"])
    except ValueError as err:
        _raise(err)
    return get_response(True, "invoice dibuat", _invoice(invoice))


@router.get("/invoices")
async def invoices(user: dict = Depends(require_role(*ADMIN_ROLES))):
    query = {} if user.get("role") == "superadmin" else {"org_id": _org_id(user)}
    rows = get_db().invoices.find(query).sort("created_at", -1).limit(200)
    return get_response(True, "ok", [_invoice(i) for i in rows])


@router.post("/invoices/{invoice_id}/mark")
async def mark_invoice(invoice_id: str, body: dict = Body(...), user: dict = Depends(require_role("superadmin"))):
    try:
        billing_service.mark_invoice(get_db(), _oid(invoice_id), body.get("status"), user["_id"])
    except ValueError as err:
        _raise(err)
    return get_response(True, "invoice diperbarui", None)


@router.get("/notifications")
async def notifications(user: dict = Depends(get_current_user)):
    """Credit notifications of the current period (80%, exhausted, fallback on/off) not yet read by this user."""
    db = get_db()
    org_id = _org_id(user)
    rows = list(db.notifications.find({"org_id": org_id, "read_by": {"$ne": user["_id"]}}).sort("at", -1).limit(20))
    return get_response(True, "ok", [{"_id": str(n["_id"]), "type": n["type"], "at": n["at"]} for n in rows])


@router.post("/notifications/{notification_id}/read")
async def read_notification(notification_id: str, user: dict = Depends(get_current_user)):
    get_db().notifications.update_one({"_id": _oid(notification_id), "org_id": _org_id(user)},
                                      {"$addToSet": {"read_by": user["_id"]}})
    return get_response(True, "ok", None)


@router.post("/webhook/{provider}", dependencies=[Depends(get_current_user)])
async def webhook(provider: str):
    """Reserved for a payment gateway (PRD §9: not active yet)."""
    raise ApiError(501, "NOT_IMPLEMENTED", "Payment gateway belum aktif")


# ------------------------------------------------------------------ superadmin catalog


@admin_router.get("/orgs")
async def list_orgs(user: dict = Depends(require_role("superadmin"))):
    db = get_db()
    out = []
    for org in db.organizations.find().sort("created_at", -1):
        sub = db.subscriptions.find_one({"org_id": org["_id"]}) or {}
        out.append({"_id": str(org["_id"]), "name": org["name"], "slug": org["slug"], "status": org.get("status"),
                    "plan_id": sub.get("plan_id"), "members": db.user.count_documents({"org_id": org["_id"]})})
    return get_response(True, "ok", out)


@admin_router.post("/orgs")
async def add_org(body: dict = Body(...), user: dict = Depends(require_role("superadmin"))):
    name = str(body.get("name", "")).strip()
    if not 2 <= len(name) <= 120:
        raise validation("Nama organisasi 2-120 karakter")
    org = create_org(get_db(), name)
    return get_response(True, "organisasi dibuat", {"_id": str(org["_id"]), "slug": org["slug"]})


@admin_router.put("/orgs/{org_id}")
async def update_org(org_id: str, body: dict = Body(...), user: dict = Depends(require_role("superadmin"))):
    """Freeze/unfreeze an organization, or assign a contract plan without an invoice."""
    db = get_db()
    oid = _oid(org_id)
    if db.organizations.find_one({"_id": oid}) is None:
        raise not_found("Organisasi tidak ditemukan")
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
    return get_response(True, "organisasi diperbarui", None)


@admin_router.get("/plans")
async def admin_plans(user: dict = Depends(require_role("superadmin"))):
    rows = get_db().plans.find().sort("sort", 1)
    return get_response(True, "ok", [{k: v for k, v in p.items() if k != "_id"} for p in rows])


@admin_router.put("/plans/{plan_id}")
async def admin_update_plan(plan_id: str, body: dict = Body(...), user: dict = Depends(require_role("superadmin"))):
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
    if get_db().plans.update_one({"plan_id": plan_id}, {"$set": update}).matched_count == 0:
        raise not_found("Plan tidak ditemukan")
    return get_response(True, "plan diperbarui", None)


@admin_router.get("/catalog")
async def admin_catalog(user: dict = Depends(require_role("superadmin"))):
    rows = get_db().pricing_catalog.find().sort([("stage", 1), ("tier", 1)])
    return get_response(True, "ok", [{k: v for k, v in r.items() if k != "_id"} for r in rows])


@admin_router.put("/catalog/{stage}/{tier}")
async def admin_update_catalog(stage: str, tier: str, body: dict = Body(...), user: dict = Depends(require_role("superadmin"))):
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
    return get_response(True, "katalog diperbarui", {"version": version})


@admin_router.get("/alerts")
async def admin_alerts(resolved: bool = False, user: dict = Depends(require_role("superadmin"))):
    """Compliance mismatches and ledger anomalies found by the jobs service."""
    rows = get_db().alerts.find({"resolved": resolved}).sort("at", -1).limit(200)
    return get_response(True, "ok", [{k: (str(v) if isinstance(v, ObjectId) else v) for k, v in r.items()} for r in rows])


@admin_router.put("/alerts/{alert_id}")
async def resolve_alert(alert_id: str, user: dict = Depends(require_role("superadmin"))):
    get_db().alerts.update_one({"_id": _oid(alert_id)}, {"$set": {"resolved": True, "resolved_by": user["_id"]}})
    return get_response(True, "alert ditandai selesai", None)


@admin_router.get("/models")
async def admin_models(user: dict = Depends(require_role("superadmin"))):
    rows = get_db().model_registry.find().sort("released_at", -1)
    return get_response(True, "ok", [{**{k: v for k, v in r.items() if k != "_id"}, "_id": str(r["_id"])} for r in rows])


@admin_router.post("/models")
async def admin_add_model(body: dict = Body(...), user: dict = Depends(require_role("superadmin"))):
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
    card_id = get_db().model_registry.insert_one(card).inserted_id
    return get_response(True, "model card disimpan", {"_id": str(card_id)})
