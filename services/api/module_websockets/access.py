"""WebSocket authentication and per-organization filtering (DESIGN §4.7, F1.9)."""
import logging

from fastapi import WebSocket
from starlette.concurrency import run_in_threadpool

log = logging.getLogger("uvicorn.error")

CLOSE_UNAUTHENTICATED = 4401


async def authenticate(websocket: WebSocket):
    """Return the user for `?token=`, or close the socket with 4401 and return None."""
    from auth import user_from_token  # imported here so the module loads without JWT_SECRET_KEY in tests

    token = websocket.query_params.get("token")
    try:
        if not token:
            raise ValueError("missing token")
        # the user lookup is a blocking pymongo call: keep it off the event loop
        return await run_in_threadpool(user_from_token, token)
    except Exception as exc:
        log.warning("websocket auth rejected: %s %s", type(exc).__name__, getattr(exc, "detail", exc))
        await websocket.close(code=CLOSE_UNAUTHENTICATED)
        return None


def station_keys(user):
    """`NET.STA` codes whose live waveform the user may watch; None = every station (superadmin)."""
    if user.get("role") == "superadmin":
        return None
    from configuration.database import get_db

    db = get_db()
    ids = [l["station_id"] for l in db.org_stations.find({"org_id": user.get("org_id"), "enabled": True}, {"station_id": 1})]
    return {f"{s.get('network')}.{s.get('code')}" for s in db.station.find({"_id": {"$in": ids}}, {"network": 1, "code": 1})}


def _context(message):
    if isinstance(message, dict):
        return message.get("pipeline_ctx")
    if isinstance(message, list) and message and isinstance(message[0], dict):
        return message[0].get("pipeline_ctx")
    return None


def visible_to(user):
    """Predicate: should `user` receive this Kafka message?"""

    def visible(message) -> bool:
        ctx = _context(message)
        if ctx is None:
            # shortcut: messages from before F3 carry no pipeline_ctx; remove once every worker sends it
            return True
        if ctx.get("source") != "live":
            return False  # Workbench results are read through /runs, never pushed live
        if user.get("role") == "superadmin":
            return True
        return str(user.get("org_id")) in {str(o) for o in ctx.get("org_ids") or []}

    return visible
