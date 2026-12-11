"""Links to the partner platforms (Synerra weather) for the navbar and the event page."""
from fastapi import APIRouter, Depends, Query

from auth import get_current_user
from services.synerra_service import synerra_url, weather_near
from utils.util import get_response

router = APIRouter(prefix="/api/v1/platform", tags=["platform"])
weather_router = APIRouter(prefix="/api/v1/weather", tags=["platform"])


@router.get("/config")
def platform_config():
    """Public: the shell shows the "Cuaca · Synerra" link only when Synerra is configured."""
    return get_response(True, "ok", {"synerra_url": synerra_url()})


@weather_router.get("/near")
def weather_near_point(
    lat: str = Query(None),
    lon: str = Query(None),
    user: dict = Depends(get_current_user),
):
    """Weather around an event location from Synerra (nearest station and nowcast)."""
    return get_response(True, "ok", weather_near(lat, lon))
