"""Append-only, hash-chained audit log (`audit_log`, DESIGN §3.3).

Each entry stores `seq` (unique, +1 per entry), the previous entry's hash and its own hash:
sha256(prev_hash + canonical JSON of the entry). Changing or deleting an entry breaks the
chain, which `verify_chain` reports. Nothing in the API updates or deletes entries."""
import hashlib
import json
import logging
from datetime import datetime, timezone

from bson import ObjectId
from fastapi.routing import APIRoute
from pymongo.errors import DuplicateKeyError

GENESIS = "0" * 64
HASHED = ("at", "actor_id", "actor_username", "org_id", "action", "object_type", "object_id", "ip", "result", "detail", "seq", "prev_hash")
SECRET_WORDS = ("password", "token", "secret")


def _plain(value):
    if isinstance(value, datetime):  # Mongo hands back naive UTC with millisecond precision
        return value.replace(tzinfo=None).isoformat(timespec="milliseconds")
    if isinstance(value, ObjectId):
        return str(value)
    raise TypeError(type(value))


def entry_hash(entry: dict) -> str:
    body = json.dumps({k: entry.get(k) for k in HASHED}, sort_keys=True, separators=(",", ":"), default=_plain)
    return hashlib.sha256((entry.get("prev_hash", "") + body).encode()).hexdigest()


def client_ip(request):
    if request is None:
        return None
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else None


def record(db, request, actor, action, object_type=None, object_id=None, result="success", detail=None, org_id=None):
    """Write one audit entry. Never raises: a failed write is logged, the request goes on."""
    try:
        actor = actor or {}
        now = datetime.now(timezone.utc)
        entry = {
            "at": now.replace(microsecond=now.microsecond // 1000 * 1000),
            "actor_id": actor.get("_id"),
            "actor_username": actor.get("username"),
            "org_id": org_id if org_id is not None else actor.get("org_id"),
            "action": action,
            "object_type": object_type,
            "object_id": str(object_id) if object_id is not None else None,
            "ip": client_ip(request),
            "result": result,
            "detail": {k: v for k, v in (detail or {}).items() if not any(w in k.lower() for w in SECRET_WORDS)},
        }
        for _ in range(5):  # the unique seq index serializes concurrent writers
            last = db.audit_log.find_one(sort=[("seq", -1)])
            entry["seq"] = last["seq"] + 1 if last else 1
            entry["prev_hash"] = last["hash"] if last else GENESIS
            entry["hash"] = entry_hash(entry)
            try:
                db.audit_log.insert_one(dict(entry))
                return
            except DuplicateKeyError:
                continue
        logging.error("audit entry %s dropped after 5 seq conflicts", action)
    except Exception:
        logging.exception("audit entry %s could not be written", action)


READ_METHODS = ("GET", "HEAD", "OPTIONS")


class AuditedRoute(APIRoute):
    """Route class for the older routers: each write not audited by its own handler is recorded
    as `data.write` with method and path (never the body). Paths in `skip` audit themselves or
    only compute."""

    skip = frozenset({
        "/api/v1/user/login", "/api/v1/user/updatepassword", "/api/v1/user/resetpassword",
        "/api/v1/event/commit", "/api/v1/origin/psteoritical",
    })

    def get_route_handler(self):
        handler = super().get_route_handler()

        async def audited(request):
            response = await handler(request)
            if request.method not in READ_METHODS and request.url.path not in self.skip:
                try:
                    ok = response.status_code < 400 and json.loads(response.body).get("status") is not False
                except Exception:
                    ok = response.status_code < 400
                from configuration.database import get_db

                record(get_db(), request, getattr(request.state, "user", None), "data.write",
                       result="success" if ok else "failure",
                       detail={"method": request.method, "path": request.url.path})
            return response

        return audited


def verify_chain(db) -> int | None:
    """seq of the first broken entry, or None when the whole chain is intact."""
    prev, expected_seq = GENESIS, 1
    for entry in db.audit_log.find().sort("seq", 1):
        if entry["seq"] != expected_seq or entry["prev_hash"] != prev or entry_hash(entry) != entry["hash"]:
            return entry["seq"]
        prev, expected_seq = entry["hash"], expected_seq + 1
    return None
