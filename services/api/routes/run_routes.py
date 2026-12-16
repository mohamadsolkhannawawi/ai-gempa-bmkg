"""Workbench: upload, estimate, run, compare, results (DESIGN §4.5, F4)."""
import os
import secrets
import shutil

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, Body, Depends, File, Request, UploadFile

from auth import WRITE_ROLES, require_role
from configuration.database import get_db
from services import billing_service
from services.pipeline_service import compile_spec, spec_hash
from services.pricing_service import PricingService, normalize_spec, to_credits
from services.run_service import (
    RunError,
    new_run_id,
    now,
    run_dir,
    run_waveform,
    save_upload,
    source_station_hours,
    summarise_upload,
    unknown_stations,
)
from utils import audit
from utils.errors import ApiError, not_found, validation
from utils.util import convert_object_ids, get_response

router = APIRouter(prefix="/api/v1/runs", tags=["workbench"])
RESULT_COLLECTIONS = ("pick", "arrival", "cluster", "event")


def _raise(err: RunError):
    status = 413 if err.code == "UPLOAD_TOO_LARGE" else 400
    raise ApiError(status, err.code, err.message, err.detail)


def _org(user):
    if not user.get("org_id"):
        raise ApiError(403, "FORBIDDEN", "Akun ini belum terhubung ke organisasi")
    return user["org_id"]


def _visible_station(db, org_id, station_id):
    try:
        sid = ObjectId(station_id)
    except (InvalidId, TypeError):
        raise validation("station_id tidak valid")
    station = db.station.find_one({"_id": sid, "$or": [{"owner_org_id": None}, {"owner_org_id": {"$exists": False}},
                                                       {"owner_org_id": org_id}]})
    if station is None:
        raise not_found("Stasiun tidak ditemukan")
    return {"station_id": str(station["_id"]), "network": station["network"], "code": station["code"],
            "server_fdsn": station.get("server_fdsn")}


def _prepare(db, user, body):
    """Validate the source, return (source_type, inputs, station_hours, compile inputs)."""
    org_id = _org(user)
    source_type = body.get("source_type")
    inputs = dict(body.get("inputs") or {})
    upload = None
    if source_type == "upload":
        upload = db.uploads.find_one({"upload_id": inputs.get("upload_id"), "org_id": org_id})
        if upload is None:
            raise not_found("Unggahan tidak ditemukan; unggah ulang")
        inputs = {"upload_id": upload["upload_id"], "dir": upload["dir"]}
    elif source_type in ("fdsn", "snapshot"):
        ids = inputs.get("stations") or []
        if not ids or len(ids) > 50:
            raise validation("Pilih 1-50 stasiun")
        inputs["stations"] = [_visible_station(db, org_id, s) for s in ids]
        if source_type == "fdsn" and inputs.get("server", "local") not in ("local", "station"):
            raise validation("server harus local atau station")
    try:
        hours = source_station_hours(source_type, inputs, upload)
    except RunError as err:
        _raise(err)
    except (KeyError, TypeError, ValueError):
        raise validation("Input sumber data tidak lengkap")
    summary = (upload or {}).get("summary") or {}
    compile_inputs = {"picks": summary.get("picks_csv", False), "clusters": summary.get("clusters_csv", False)}
    return source_type, inputs, hours, compile_inputs


def _quote(db, org_id, spec, hours, compile_inputs):
    pricing = PricingService(db)
    sub = billing_service.subscription(db, org_id)
    plan = billing_service.plan_doc(db, sub["plan_id"])
    result = compile_spec(spec, pricing, "workbench", plan, None, compile_inputs)
    cost = 0 if not result["valid"] else pricing.charge(spec, hours)
    return result, cost


@router.post("/upload")
def upload(file: UploadFile = File(...), user: dict = Depends(require_role(*WRITE_ROLES))):
    db = get_db()
    org_id = _org(user)
    try:
        upload_id, directory = save_upload(org_id, file.filename, file.file)
        summary = summarise_upload(directory)
    except RunError as err:
        _raise(err)
    missing = unknown_stations(db, org_id, summary, directory)
    db.uploads.insert_one({"upload_id": upload_id, "org_id": org_id, "created_by": user["_id"], "dir": directory,
                           "summary": summary, "created_at": now()})
    return get_response(True, "file diterima", {"upload_id": upload_id, "summary": summary, "unknown_stations": missing})


@router.post("/estimate")
def estimate(body: dict = Body(...), user: dict = Depends(require_role(*WRITE_ROLES))):
    db = get_db()
    org_id = _org(user)
    source_type, inputs, hours, compile_inputs = _prepare(db, user, body)
    out = []
    for spec in body.get("specs") or [body.get("spec")]:
        result, cost = _quote(db, org_id, normalize_spec(spec or {}), hours, compile_inputs)
        out.append({**result, "station_hours": round(hours, 4), "credits": to_credits(cost)})
    bal = billing_service.balance(db, org_id)
    return get_response(True, "ok", {"runs": out, "credits_left": to_credits(bal["left"])})


@router.post("")
def create_runs(request: Request, body: dict = Body(...), user: dict = Depends(require_role(*WRITE_ROLES))):
    """One run, or two with the same input for compare mode (FR-W2). Credits are reserved now."""
    db = get_db()
    org_id = _org(user)
    specs = [normalize_spec(s or {}) for s in (body.get("specs") or [body.get("spec")])]
    if not 1 <= len(specs) <= 2:
        raise validation("Satu konfigurasi, atau dua untuk mode bandingkan")
    source_type, inputs, hours, compile_inputs = _prepare(db, user, body)
    if source_type == "upload":
        summary = db.uploads.find_one({"upload_id": inputs["upload_id"]})["summary"]
        missing = unknown_stations(db, org_id, summary, inputs["dir"])
        if missing:
            raise ApiError(400, "UNKNOWN_STATIONS", "Tambahkan stasiun ini dulu atau sertakan stations.csv", missing)
    quotes = []
    for spec in specs:
        result, cost = _quote(db, org_id, spec, hours, compile_inputs)
        if not result["valid"]:
            first = result["errors"][0]
            raise ApiError(400, first["code"], first["message"], result)
        quotes.append((spec, result, cost))
    total = sum(q[2] for q in quotes)
    org = db.organizations.find_one({"_id": org_id}) or {}
    cap = (org.get("settings") or {}).get("workbench_max_credits_per_run")
    if cap is not None and max(q[2] for q in quotes) > cap * 1000:
        raise ApiError(400, "RUN_TOO_EXPENSIVE", f"Satu run melebihi batas {cap} kredit organisasi")
    bal = billing_service.balance(db, org_id)
    if bal["left"] < total:
        raise ApiError(402, "CREDITS_EXHAUSTED", "Kredit tidak cukup untuk run ini",
                       {"needed": to_credits(total), "left": to_credits(bal["left"])})
    group = "cmp_" + secrets.token_hex(6) if len(specs) > 1 else None
    runs = []
    for spec, result, cost in quotes:
        run_id = new_run_id()
        if not billing_service.reserve(db, org_id, cost, "workbench", run_id):  # another run took the credits meanwhile
            raise ApiError(402, "CREDITS_EXHAUSTED", "Kredit tidak cukup untuk run ini", {"needed": to_credits(cost)})
        pricing = PricingService(db)
        weight, billing_weight = pricing.weight_per_station_hour(spec)
        doc = {
            "run_id": run_id, "org_id": org_id, "created_by": user["_id"], "source_type": source_type,
            "inputs": inputs, "spec": spec, "spec_hash": spec_hash(spec), "tier_status": result["tier_status"],
            "weight": weight, "billing_weight": billing_weight, "compare_group_id": group, "status": "queued",
            "progress": {}, "station_hours": round(hours, 4), "credits_reserved": cost, "credits_charged": None,
            "created_at": now(), "finished_at": None, "label": body.get("label"),
        }
        try:
            db.analysis_runs.insert_one(doc)
        except Exception:
            billing_service.refund(db, org_id, cost, run_id, "workbench")
            raise
        audit.record(db, request, user, "run.create", "analysis_run", run_id, org_id=org_id,
                     detail={"source_type": source_type, "spec_hash": doc["spec_hash"], "credits_reserved": cost})
        runs.append({"run_id": run_id, "status": "queued", "credits": to_credits(cost), "compare_group_id": group})
    return get_response(True, "run dibuat", runs)


def _run_view(doc) -> dict:
    out = {k: v for k, v in doc.items() if k not in ("_id", "org_id", "created_by", "inputs")}
    out["credits_reserved"] = to_credits(doc.get("credits_reserved") or 0)
    if doc.get("credits_charged") is not None:
        out["credits_charged"] = to_credits(doc["credits_charged"])
    out["source"] = {"type": doc["source_type"],
                     **{k: v for k, v in (doc.get("inputs") or {}).items() if k in ("upload_id", "start", "end", "minutes", "server")}}
    return convert_object_ids(out)


def _load(db, user, run_id):
    run = db.analysis_runs.find_one({"run_id": run_id, "org_id": _org(user)})
    if run is None:
        raise not_found("Run tidak ditemukan")
    return run


@router.get("")
def list_runs(compare_group: str | None = None, page: int = 1, user: dict = Depends(require_role(*WRITE_ROLES))):
    query = {"org_id": _org(user)}
    if compare_group:
        query["compare_group_id"] = compare_group
    rows = get_db().analysis_runs.find(query).sort("created_at", -1).skip((max(page, 1) - 1) * 20).limit(20)
    return get_response(True, "ok", [_run_view(r) for r in rows])


@router.get("/{run_id}")
def get_run(run_id: str, user: dict = Depends(require_role(*WRITE_ROLES))):
    return get_response(True, "ok", _run_view(_load(get_db(), user, run_id)))


@router.get("/{run_id}/results")
def run_results(run_id: str, user: dict = Depends(require_role(*WRITE_ROLES))):
    db = get_db()
    run = _load(db, user, run_id)
    out = {}
    for name in RESULT_COLLECTIONS:
        docs = list(db[name].find({"run_id": run["run_id"], "source": "sandbox", "org_ids": run["org_id"]}).limit(2000))
        if name in ("pick", "arrival"):  # station code for the result page's waveform markers
            ids = list({d["station_id"] for d in docs if d.get("station_id")})
            codes = {s["_id"]: f"{s['network']}.{s['code']}" for s in db.station.find({"_id": {"$in": ids}}, {"network": 1, "code": 1})}
            for d in docs:
                if d.get("station_id") in codes:
                    d["station"] = codes[d["station_id"]]
        if name == "event":  # magnitude values live in their own collection
            ids = [m for d in docs for m in d.get("magnitude_ids", [])]
            mags = {m["_id"]: m for m in db.magnitude.find({"_id": {"$in": ids}}, {"type": 1, "value": 1, "uncertainty": 1})}
            for d in docs:
                d["magnitudes"] = [mags[m] for m in d.get("magnitude_ids", []) if m in mags]
        out[name] = convert_object_ids(docs)
    return get_response(True, "ok", out)


@router.get("/{run_id}/waveform")
def run_waveform_route(run_id: str, station: str = None, user: dict = Depends(require_role(*WRITE_ROLES))):
    """The run's input waveform, reduced for drawing (DESIGN §4.5)."""
    run = _load(get_db(), user, run_id)
    return get_response(True, "ok", run_waveform(run["run_id"], station))


@router.delete("/{run_id}")
def delete_run(request: Request, run_id: str, user: dict = Depends(require_role(*WRITE_ROLES))):
    db = get_db()
    run = _load(db, user, run_id)
    if user.get("role") == "operator" and run["created_by"] != user["_id"]:
        raise ApiError(403, "FORBIDDEN", "Hanya pembuat run atau admin organisasi yang dapat menghapus")
    if run["status"] in ("queued", "running"):
        raise ApiError(409, "RUN_ACTIVE", "Run masih berjalan")
    billing_service.settle_run(db, run)  # the jobs service cannot see a deleted run
    for name in RESULT_COLLECTIONS + ("magnitude",):
        db[name].delete_many({"run_id": run["run_id"]})
    db.analysis_runs.delete_one({"_id": run["_id"]})
    shutil.rmtree(run_dir(run["run_id"]), ignore_errors=True)
    upload_id = (run.get("inputs") or {}).get("upload_id")
    if upload_id and not db.analysis_runs.find_one({"inputs.upload_id": upload_id}):
        upload_doc = db.uploads.find_one({"upload_id": upload_id})
        if upload_doc:
            shutil.rmtree(upload_doc["dir"], ignore_errors=True)
            db.uploads.delete_one({"_id": upload_doc["_id"]})
    audit.record(db, request, user, "run.delete", "analysis_run", run["run_id"], org_id=run["org_id"],
                 detail={"label": run.get("label"), "status": run["status"]})
    return get_response(True, "run dihapus", None)
