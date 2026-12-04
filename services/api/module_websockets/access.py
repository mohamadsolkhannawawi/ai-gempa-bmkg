"""WebSocket authentication and per-organization filtering (DESIGN §4.7, F1.9)."""
from fastapi import WebSocket

CLOSE_UNAUTHENTICATED = 4401


async def authenticate(websocket: WebSocket):
    """Return the user for `?token=`, or close the socket with 4401 and return None."""
    from auth import user_from_token  # imported here so the module loads without JWT_SECRET_KEY in tests

    token = websocket.query_params.get("token")
    try:
        if not token:
            raise ValueError("missing token")
        return user_from_token(token)
    except Exception:
        await websocket.close(code=CLOSE_UNAUTHENTICATED)
        return None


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
