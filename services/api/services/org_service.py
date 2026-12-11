"""Organizations: creation, the default organization and the migration of legacy users."""
import re
from datetime import datetime, timezone

DEFAULT_ORG_SLUG = "seisra-default"
DEFAULT_ORG_NAME = "Seisra Default"

# Called with (db, org_id) after an organization is created. billing_service registers the
# hook that gives a new organization the free plan and the default pipeline (PRD BR1).
_on_org_created = []


def on_org_created(callback):
    _on_org_created.append(callback)
    return callback


def now():
    return datetime.now(timezone.utc)


def slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "org"


def _unique_slug(db, name: str) -> str:
    base = slugify(name)
    slug, n = base, 2
    while db.organizations.find_one({"slug": slug}):
        slug, n = f"{base}-{n}", n + 1
    return slug


def create_org(db, name: str) -> dict:
    org = {
        "name": name.strip(),
        "slug": _unique_slug(db, name),
        "status": "active",
        "settings": {"workbench_max_credits_per_run": 2000, "fallback_station_ids": []},
        "created_at": now(),
    }
    org["_id"] = db.organizations.insert_one(org).inserted_id
    for callback in _on_org_created:
        callback(db, org["_id"])
    return org


def ensure_default_org(db) -> dict:
    org = db.organizations.find_one({"slug": DEFAULT_ORG_SLUG})
    if org is None:
        org = {
            "name": DEFAULT_ORG_NAME,
            "slug": DEFAULT_ORG_SLUG,
            "status": "active",
            "settings": {"workbench_max_credits_per_run": 2000, "fallback_station_ids": []},
            "created_at": now(),
        }
        org["_id"] = db.organizations.insert_one(org).inserted_id
    for callback in _on_org_created:  # idempotent hooks: they skip what already exists
        callback(db, org["_id"])
    return org


def migrate_users(db) -> int:
    """Give every user without an organization the default one, and map role `user` to
    `operator`. The old role is kept in `legacy_role`, so the change can be reverted.
    Stations the users followed become the organization's stations (F2.8)."""
    org = ensure_default_org(db)
    changed = 0
    for user in db.user.find({"org_id": {"$exists": False}}):
        update = {"org_id": org["_id"]}
        if user.get("role") not in ("superadmin", "org_admin", "operator", "viewer"):
            update["legacy_role"] = user.get("role")
            update["role"] = "operator"
        db.user.update_one({"_id": user["_id"]}, {"$set": update})
        changed += 1
    for user in db.user.find({"org_id": org["_id"]}):
        disabled = {str(s) for s in user.get("disable_stations") or []}
        for station_id in user.get("stations") or []:
            db.org_stations.update_one(
                {"org_id": org["_id"], "station_id": station_id},
                {"$setOnInsert": {"enabled": str(station_id) not in disabled, "added_at": now()}},
                upsert=True,
            )
    _migrate_default_plan(db, org["_id"])
    # results made before organizations existed belong to the default organization (F3.8)
    for collection in ("pick", "arrival", "cluster", "event", "magnitude"):
        db[collection].update_many({"org_ids": {"$exists": False}}, {"$set": {"org_ids": [org["_id"]], "source": "live"}})
    return changed


def _migrate_default_plan(db, org_id):
    """The pre-existing organization keeps operating: it moves from the free plan to Institusi once."""
    from services import billing_service

    sub = db.subscriptions.find_one({"org_id": org_id})
    if sub and sub["plan_id"] == billing_service.FREE_PLAN and not sub.get("migrated"):
        billing_service.assign_plan(db, org_id, "institusi")
        db.subscriptions.update_one({"org_id": org_id}, {"$set": {"migrated": True}})


def org_station_ids(db, org_id) -> list:
    """Stations the organization has switched on (org_stations), as strings, catalog order.
    Replaces the per-user `stations` list of the single-tenant app for every page that lists
    "my stations" (Stasiun, Trace, Beranda)."""
    if org_id is None:
        return []
    return [str(link["station_id"]) for link in
            db.org_stations.find({"org_id": org_id, "enabled": True}, {"station_id": 1}).sort("added_at", 1)]


def org_summary(org) -> dict:
    return None if org is None else {"id": str(org["_id"]), "name": org["name"], "slug": org["slug"]}
