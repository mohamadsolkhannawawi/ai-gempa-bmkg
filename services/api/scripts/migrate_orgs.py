#!/usr/bin/env python3
"""Put every existing user into the default organization (F1.2). Safe to run on every start."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from configuration.database import get_db  # noqa: E402
import services.billing_service  # noqa: E402,F401  (registers the new-organization hooks)
from services.org_service import migrate_users  # noqa: E402

if __name__ == "__main__":
    print(f"[migrate] users moved into the default organization: {migrate_users(get_db())}")
