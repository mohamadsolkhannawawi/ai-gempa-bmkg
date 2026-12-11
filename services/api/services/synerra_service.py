"""Link to Synerra, the partner weather platform (ARCHITECTURE "Integrasi Synerra").

Seisra only reads Synerra's public weather endpoint, server-side, so the browser never calls
another origin and Synerra's address stays in the server configuration (`SYNERRA_URL`).
"""
import logging
import math
import os

import requests

from utils.errors import ApiError, validation

TIMEOUT = 5  # seconds; the event page shows the weather card empty rather than waiting longer
FIELDS = ("query", "station", "nowcast", "url")


def synerra_url():
    """Synerra base URL without a trailing slash, or None when the integration is off."""
    url = (os.getenv("SYNERRA_URL") or "").strip().rstrip("/")
    return url or None


def _coordinate(value, name, limit):
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise validation(f"{name} harus berupa angka")
    if not math.isfinite(number) or abs(number) > limit:
        raise validation(f"{name} harus di antara -{limit} dan {limit}")
    return number


def weather_near(lat, lon):
    """Weather around a point from Synerra: nearest station and nowcast, each null when absent."""
    lat = _coordinate(lat, "lat", 90)
    lon = _coordinate(lon, "lon", 180)
    base = synerra_url()
    if base is None:
        raise ApiError(503, "SYNERRA_UNAVAILABLE", "Integrasi cuaca Synerra belum dikonfigurasi")
    try:
        response = requests.get(f"{base}/api/weather/near", params={"lat": lat, "lon": lon}, timeout=TIMEOUT)
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict):
            raise ValueError("unexpected payload")
    except (requests.RequestException, ValueError) as exc:
        logging.warning("Synerra weather lookup failed: %s", type(exc).__name__)
        raise ApiError(503, "SYNERRA_UNAVAILABLE", "Data cuaca Synerra sedang tidak dapat diambil")
    data = {key: payload.get(key) for key in FIELDS}
    # The link is rendered as-is in the UI: only accept one that points into Synerra itself.
    url = data.get("url")
    if not (isinstance(url, str) and (url == base or url.startswith(base + "/"))):
        data["url"] = base + "/"
    return data
