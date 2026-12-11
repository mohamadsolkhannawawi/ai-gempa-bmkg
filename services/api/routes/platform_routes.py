"""Links to the partner platforms (Synerra weather) for the navbar and the event page."""
from fastapi import APIRouter

from services.synerra_service import synerra_url
from utils.util import get_response

router = APIRouter(prefix="/api/v1/platform", tags=["platform"])


@router.get("/config")
def platform_config():
    """Public: the shell shows the "Cuaca · Synerra" link only when Synerra is configured."""
    return get_response(True, "ok", {"synerra_url": synerra_url()})
