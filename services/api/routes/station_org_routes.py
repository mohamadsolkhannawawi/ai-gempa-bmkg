"""Station catalog, organization stations, connection test and import (DESIGN §4.4, F2.8-F2.9).

Included after routes/station_routes.py so the legacy exact paths (/station/update, ...) match first."""
import ast
import csv
import io
import ipaddress
import json
import math
import os
import secrets
import socket
import urllib.request
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, Body, Depends, Request

from auth import ADMIN_ROLES, get_current_user, require_role
from configuration.database import get_db
from services import billing_service
from services.lane_service import sync_lanes
from services.station_service import vertical_channel
from utils import audit
from utils.errors import ApiError, not_found, validation
from utils.util import get_response

router = APIRouter(prefix="/api/v1/station", tags=["station"])

MAX_IMPORT_ROWS = 500
CONNECT_TIMEOUT = 5
# Resolve catalog aliases before checking the destination host. The runner
# accepts these same providers, with GFZ handled by ObsPy directly.
FDSN_CATALOG_URLS = {
    "EARTHSCOPE": "https://service.earthscope.org",
    "AUSPASS": "http://auspass.edu.au",
    "GFZ": "https://geofon.gfz.de",
}
FIELDS = ("name", "code", "network", "location", "channel", "latitude", "longitude", "elevation",
          "server_seedlink", "server_fdsn")


def _now():
    return datetime.now(timezone.utc)


def _oid(value, what="id"):
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        raise validation(f"{what} tidak valid")


def _visible(user) -> dict:
    """Shared catalog plus the user's own organization's stations."""
    if user.get("role") == "superadmin":
        return {}
    return {"$or": [{"owner_org_id": None}, {"owner_org_id": {"$exists": False}}, {"owner_org_id": user.get("org_id")}]}


def _station(doc, enabled=None) -> dict:
    out = {k: doc.get(k) for k in FIELDS}
    out["_id"] = str(doc["_id"])
    out["owner_org_id"] = str(doc["owner_org_id"]) if doc.get("owner_org_id") else None
    if enabled is not None:
        out["enabled"] = enabled
    return out


def _clean(body) -> dict:
    """Validate a station payload (form, API or import row)."""
    data = {}
    for key in ("name", "code", "network", "location", "server_seedlink", "server_fdsn"):
        data[key] = (str(body.get(key) or "")).strip() or None
    if not data["code"] or not data["network"]:
        raise ValueError("code dan network wajib diisi")
    channels = body.get("channel") or []
    if isinstance(channels, str):
        try:
            channels = ast.literal_eval(channels) if channels.strip().startswith("[") else channels.replace("|", ",").split(",")
        except (ValueError, SyntaxError):
            raise ValueError("format channel tidak valid")
    data["channel"] = [str(c).strip().upper() for c in channels if str(c).strip()]
    for key, low, high in (("latitude", -90, 90), ("longitude", -180, 180)):
        try:
            value = float(body.get(key))
        except (TypeError, ValueError):
            raise ValueError(f"{key} wajib berupa angka")
        if not low <= value <= high:
            raise ValueError(f"{key} di luar rentang {low}..{high}")
        data[key] = value
    elevation = body.get("elevation")
    try:
        data["elevation"] = None if elevation in (None, "") else float(elevation)
    except (TypeError, ValueError):
        raise ValueError("elevation wajib berupa angka")
    return data


# ------------------------------------------------------------------ catalog & organization stations


@router.get("/catalog")
def catalog(q: str | None = None, network: str | None = None, page: int = 1, limit: int = 50,
                  user: dict = Depends(get_current_user)):
    db = get_db()
    query = _visible(user)
    if network:
        query = {"$and": [query, {"network": network}]} if query else {"network": network}
    if q:
        import re

        pattern = {"$regex": re.escape(q), "$options": "i"}
        search = {"$or": [{"name": pattern}, {"code": pattern}]}
        query = {"$and": [query, search]} if query else search
    limit = max(1, min(limit, 200))
    page = max(1, page)
    total = db.station.count_documents(query)
    rows = db.station.find(query).sort([("network", 1), ("code", 1)]).skip((page - 1) * limit).limit(limit)
    enabled = {}
    if user.get("org_id"):
        enabled = {r["station_id"]: r["enabled"] for r in db.org_stations.find({"org_id": user["org_id"]})}
    return get_response(True, "ok", {"stations": [_station(s, enabled.get(s["_id"], False)) for s in rows], "total": total})


@router.get("/org")
def org_stations(user: dict = Depends(get_current_user)):
    db = get_db()
    links = list(db.org_stations.find({"org_id": user.get("org_id")}))
    stations = {s["_id"]: s for s in db.station.find({"_id": {"$in": [l["station_id"] for l in links]}})}
    pairs = [(link, stations[link["station_id"]]) for link in links if link["station_id"] in stations]
    out = []
    health = iter(_waveform_statuses([s for link, s in pairs if link["enabled"]]))
    for link, station in pairs:
        row = _station(station, link["enabled"])
        row.update(next(health) if link["enabled"] else {"status": "unknown"})
        out.append(row)
    return get_response(True, "ok", sorted(out, key=lambda s: (s["network"] or "", s["code"] or "")))


_redis_client = None


def _redis():
    """One pooled client per worker (a new client per station opened a connection each time)."""
    global _redis_client
    if _redis_client is None:
        import redis

        _redis_client = redis.Redis(host=os.getenv("redis_host", "redis"), port=int(os.getenv("redis_port", "6379")),
                                    socket_timeout=1, socket_connect_timeout=1)
    return _redis_client


ONLINE_MAX_SEC = 60
LATE_MAX_SEC = 300
MAX_CLOCK_SKEW_SEC = 5
HEALTH_TAIL_SIZE = 8


def _sample_health(tail, channel, now):
    """A backfill or reconnect can append older packets after the newest live sample."""
    if not tail:
        return {"status": "offline"}
    latest = None
    expired = False
    for raw in tail:
        try:
            packet = json.loads(raw)
            end = datetime.fromisoformat(packet["endtime"].replace("Z", "+00:00"))
            if end.tzinfo is None:
                end = end.replace(tzinfo=timezone.utc)
            end = end.astimezone(timezone.utc)
            expiry = float(packet["expiration_timestamp"])
            if not math.isfinite(expiry) or (end - now).total_seconds() > MAX_CLOCK_SKEW_SEC:
                continue
            if expiry <= now.timestamp():
                expired = True
                continue
            if latest is None or end > latest:
                latest = end
        except (AttributeError, KeyError, TypeError, ValueError, OverflowError):
            continue
    if latest is None:
        return {"status": "offline" if expired else "unknown"}
    age = (now - latest).total_seconds()
    status = "offline" if age > LATE_MAX_SEC else "late" if age > ONLINE_MAX_SEC else "online"
    return {
        "status": status, "sample_channel": channel,
        "last_sample_at": latest.isoformat().replace("+00:00", "Z"),
        "sample_age_sec": round(max(0, age), 3),
    }


def _waveform_statuses(stations) -> list:
    """Use Trace's vertical channel, never a fresher horizontal component in its place.
    For horizontal-only stations, use the first configured channel. One Redis round trip."""
    channels = [vertical_channel(s) or next(iter(s.get("channel") or []), None) for s in stations]
    if not any(channels):
        return [{"status": "offline"} for _ in stations]
    try:
        pipe = _redis().pipeline(transaction=False)
        for station, channel in zip(stations, channels):
            if channel:
                location = station.get("location") or ""
                pipe.lrange(f"{station.get('network')}.{station.get('code')}.{location}.{channel}_history",
                            -HEALTH_TAIL_SIZE, -1)
        values = iter(pipe.execute())
    except Exception:
        return [{"status": "unknown"} for _ in stations]
    now = _now()
    return [_sample_health(next(values) if channel else None, channel, now) for channel in channels]


def _enable(db, org_id, station_id):
    sub = billing_service.subscription(db, org_id)
    plan = billing_service.plan_doc(db, sub["plan_id"])
    link = db.org_stations.find_one({"org_id": org_id, "station_id": station_id})
    if link and link["enabled"]:
        return
    if billing_service.stations_used(db, org_id) >= plan["station_quota"]:
        raise ApiError(409, "STATION_QUOTA_EXCEEDED", f"Kuota plan {plan['name']} {plan['station_quota']} stasiun sudah terpakai",
                       {"station_quota": plan["station_quota"]})
    db.org_stations.update_one(
        {"org_id": org_id, "station_id": station_id},
        {"$set": {"enabled": True}, "$setOnInsert": {"added_at": _now()}},
        upsert=True,
    )


@router.put("/org/{station_id}")
def set_org_station(request: Request, station_id: str, body: dict = Body(...), user: dict = Depends(require_role(*ADMIN_ROLES))):
    db = get_db()
    sid = _oid(station_id, "station_id")
    station = db.station.find_one({"_id": sid, **_visible(user)})
    if station is None:
        raise not_found("Stasiun tidak ditemukan")
    org_id = user.get("org_id")
    if body.get("enabled"):
        _enable(db, org_id, sid)
    else:
        db.org_stations.update_one({"org_id": org_id, "station_id": sid}, {"$set": {"enabled": False}})
    sync_lanes(db)
    audit.record(db, request, user, "station.enable" if body.get("enabled") else "station.disable", "station", sid,
                 detail={"code": f"{station.get('network')}.{station.get('code')}"})
    return get_response(True, "stasiun diperbarui", {"used": billing_service.stations_used(db, org_id)})


# ------------------------------------------------------------------ create / update / delete


@router.post("")
def create_station(request: Request, body: dict = Body(...), user: dict = Depends(require_role(*ADMIN_ROLES))):
    """org_admin adds a station owned by the organization; superadmin adds to the shared catalog."""
    db = get_db()
    try:
        data = _clean(body)
    except ValueError as err:
        raise validation(str(err))
    owner = None if user.get("role") == "superadmin" and not body.get("for_org") else user.get("org_id")
    if db.station.find_one({"code": data["code"], "network": data["network"], **_visible(user)}):
        raise ApiError(409, "DUPLICATE", "Stasiun dengan kode dan jaringan ini sudah ada")
    data.update({"owner_org_id": owner, "status": "enabled", "created_at": _now()})
    data["_id"] = db.station.insert_one(data).inserted_id
    if owner:
        _enable(db, owner, data["_id"])
        sync_lanes(db)
    audit.record(db, request, user, "station.create", "station", data["_id"],
                 detail={"code": f"{data['network']}.{data['code']}", "shared_catalog": owner is None})
    return get_response(True, "stasiun ditambahkan", _station(data))


def _editable(db, user, station_id):
    station = db.station.find_one({"_id": _oid(station_id, "station_id")})
    if station is None:
        raise not_found("Stasiun tidak ditemukan")
    if user.get("role") != "superadmin" and station.get("owner_org_id") != user.get("org_id"):
        raise ApiError(403, "FORBIDDEN", "Stasiun katalog bersama hanya dapat diubah superadmin")
    return station


@router.put("/{station_id}")
def update_station(request: Request, station_id: str, body: dict = Body(...),
                         user: dict = Depends(require_role(*ADMIN_ROLES))):
    db = get_db()
    station = _editable(db, user, station_id)
    try:
        data = _clean({**station, **body})
    except ValueError as err:
        raise validation(str(err))
    db.station.update_one({"_id": station["_id"]}, {"$set": data})
    changed = {k: {"from": station.get(k), "to": v} for k, v in data.items() if station.get(k) != v}
    audit.record(db, request, user, "station.update", "station", station["_id"], detail={"changed": changed})
    return get_response(True, "stasiun diperbarui", _station({**station, **data}))


@router.delete("/{station_id}")
def delete_station(request: Request, station_id: str, user: dict = Depends(require_role(*ADMIN_ROLES))):
    db = get_db()
    station = _editable(db, user, station_id)
    db.station.delete_one({"_id": station["_id"]})
    db.org_stations.delete_many({"station_id": station["_id"]})
    sync_lanes(db)
    audit.record(db, request, user, "station.delete", "station", station["_id"],
                 detail={"code": f"{station.get('network')}.{station.get('code')}"})
    return get_response(True, "stasiun dihapus", None)


# ------------------------------------------------------------------ connection test


def _public_host(host: str):
    """Block requests to private, loopback and link-local addresses (SSRF), unless the operator allows them."""
    if os.getenv("ALLOW_PRIVATE_STATION_HOSTS", "false").lower() == "true":
        return
    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror:
        raise ValueError("host tidak ditemukan")
    for info in infos:
        address = ipaddress.ip_address(info[4][0])
        if address.is_private or address.is_loopback or address.is_link_local or address.is_reserved:
            raise ValueError("host di jaringan internal tidak diizinkan")


def _test_seedlink(server, network, code):
    host, _, port = server.partition(":")
    _public_host(host)
    from obspy.clients.seedlink.basic_client import Client

    client = Client(host, port=int(port or 18000), timeout=CONNECT_TIMEOUT)
    info = client.get_info(network=network, station=code, level="channel")
    return sorted({f"{row[2] + '.' if row[2] else ''}{row[3]}" for row in info})


def _test_fdsn(server, network, code):
    server = FDSN_CATALOG_URLS.get(server.upper(), server)
    url = server if "://" in server else f"http://{server}"
    _public_host(urlparse(url).hostname or "")
    from obspy.clients.fdsn import Client

    inventory = Client(url, timeout=CONNECT_TIMEOUT).get_stations(network=network, station=code, level="channel")
    return sorted({ch.code for net in inventory for sta in net for ch in sta})


@router.post("/test-connection")
def test_connection(body: dict = Body(...), user: dict = Depends(require_role(*ADMIN_ROLES))):
    network, code = str(body.get("network", "")).strip(), str(body.get("code", "")).strip()
    if not network or not code:
        raise validation("network dan code wajib diisi")
    result, channels = {}, set()
    for key, server, probe in (("seedlink", body.get("server_seedlink"), _test_seedlink),
                               ("fdsn", body.get("server_fdsn"), _test_fdsn)):
        if not server:
            continue
        try:
            found = probe(str(server).strip(), network, code)
            result[key] = "ok" if found else "empty"
            channels.update(found)
        except socket.timeout:
            result[key] = "timeout"
        except Exception as err:  # report the reason, never fail the whole test
            result[key] = "error"
            result[f"{key}_message"] = str(err)[:200]
    if not result:
        raise validation("Isi server SeedLink atau FDSN")
    return get_response(True, "ok", {**result, "channels": sorted(channels)})


# ------------------------------------------------------------------ import


def _rows_from(body):
    fmt = body.get("format", "csv")
    if fmt == "csv":
        reader = csv.DictReader(io.StringIO(str(body.get("content", ""))))
        return list(reader)
    if fmt in ("stationxml", "url"):
        if fmt == "url":
            url = str(body.get("url", ""))
            parsed = urlparse(url)
            if parsed.scheme not in ("http", "https"):
                raise ValueError("URL harus http atau https")
            _public_host(parsed.hostname or "")
            with urllib.request.urlopen(url, timeout=CONNECT_TIMEOUT * 2) as response:
                content = response.read(5_000_000)
        else:
            content = str(body.get("content", "")).encode()
        from obspy import read_inventory

        inventory = read_inventory(io.BytesIO(content), format="STATIONXML")
        rows = []
        for net in inventory:
            for sta in net:
                rows.append({"code": sta.code, "name": sta.site.name if sta.site else sta.code, "network": net.code,
                             "latitude": sta.latitude, "longitude": sta.longitude, "elevation": sta.elevation,
                             "channel": sorted({ch.code for ch in sta}), "location": None})
        return rows
    raise ValueError("format harus csv, stationxml, atau url")


@router.post("/import/preview")
def import_preview(body: dict = Body(...), user: dict = Depends(require_role(*ADMIN_ROLES))):
    db = get_db()
    try:
        rows = _rows_from(body)
    except ValueError as err:
        raise validation(str(err))
    except Exception as err:
        raise validation(f"File tidak dapat dibaca: {str(err)[:200]}")
    if len(rows) > MAX_IMPORT_ROWS:
        raise validation(f"Maksimal {MAX_IMPORT_ROWS} baris per import")
    valid, duplicates, errors, seen = [], [], [], set()
    for number, row in enumerate(rows, start=1):
        try:
            data = _clean(row)
        except ValueError as err:
            errors.append({"row": number, "message": str(err)})
            continue
        key = (data["code"], data["network"])
        if key in seen or db.station.find_one({"code": key[0], "network": key[1], **_visible(user)}):
            duplicates.append({"row": number, "code": key[0], "network": key[1]})
            continue
        seen.add(key)
        valid.append(data)
    preview_id = "imp_" + secrets.token_hex(8)
    db.station_imports.insert_one({"preview_id": preview_id, "org_id": user.get("org_id"), "rows": valid,
                                   "created_by": user["_id"], "expires_at": _now() + timedelta(hours=1)})
    return get_response(True, "ok", {"preview_id": preview_id, "valid": valid, "duplicates": duplicates, "errors": errors})


@router.post("/import/commit")
def import_commit(request: Request, body: dict = Body(...), user: dict = Depends(require_role(*ADMIN_ROLES))):
    """Save the valid rows of a preview. They are enabled for the organization while quota allows."""
    db = get_db()
    preview = db.station_imports.find_one({"preview_id": body.get("preview_id"), "created_by": user["_id"]})
    if preview is None or billing_service.aware(preview["expires_at"]) < _now():
        raise ApiError(409, "QUOTE_EXPIRED", "Pratinjau import kedaluwarsa, unggah ulang")
    owner = None if user.get("role") == "superadmin" and not body.get("for_org") else user.get("org_id")
    added = enabled = 0
    for row in preview["rows"]:
        if db.station.find_one({"code": row["code"], "network": row["network"], **_visible(user)}):
            continue
        station_id = db.station.insert_one({**row, "owner_org_id": owner, "status": "enabled", "created_at": _now()}).inserted_id
        added += 1
        if user.get("org_id"):
            try:
                _enable(db, user["org_id"], station_id)
                enabled += 1
            except ApiError:
                pass  # over quota: saved but not enabled
    db.station_imports.delete_one({"_id": preview["_id"]})
    if enabled:
        sync_lanes(db)
    audit.record(db, request, user, "station.import", "station_import", preview["preview_id"],
                 detail={"added": added, "enabled": enabled})
    return get_response(True, "import selesai", {"added": added, "enabled": enabled})
