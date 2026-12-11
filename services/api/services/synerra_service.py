"""Link to Synerra, the partner weather platform (ARCHITECTURE "Integrasi Synerra").

Seisra only reads Synerra's public weather endpoint, server-side, so the browser never calls
another origin and Synerra's address stays in the server configuration (`SYNERRA_URL`).
"""
import os


def synerra_url():
    """Synerra base URL without a trailing slash, or None when the integration is off."""
    url = (os.getenv("SYNERRA_URL") or "").strip().rstrip("/")
    return url or None

