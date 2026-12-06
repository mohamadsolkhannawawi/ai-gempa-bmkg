"""Organization members, invitations and settings; self-signup and invite acceptance (F1.5-F1.7)."""
import hashlib
import os
import re
import secrets
from datetime import datetime, timedelta, timezone

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, Body, Depends, Request

from auth import ADMIN_ROLES, AUTH_PROVIDER, ROLES, get_current_user, local_auth_only, require_role
from configuration.database import get_db
from services import user_directory
from services.org_service import create_org
from services.user_service import check_password_policy, pwd_context, set_temporary_password
from utils import audit
from utils.errors import ApiError, forbidden, not_found, validation
from utils.mailer import public_url, send_mail
from utils.util import get_password_hash, get_response

router = APIRouter(prefix="/api/v1/org", tags=["org"])
public_router = APIRouter(prefix="/api/v1/auth", tags=["auth"])

INVITE_TTL = timedelta(hours=72)
VERIFY_TTL = timedelta(hours=48)
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,40}$")


def _now():
    return datetime.now(timezone.utc)


def _aware(value):
    """Mongo returns naive UTC datetimes; compare them as aware ones."""
    return value if value is None or value.tzinfo else value.replace(tzinfo=timezone.utc)


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _oid(value, what="id"):
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        raise validation(f"{what} tidak valid")


def _target_org(user, org_id=None):
    """org_admin acts on their own organization; superadmin may pass any org_id."""
    if user.get("role") == "superadmin" and org_id:
        return _oid(org_id, "org_id")
    if not user.get("org_id"):
        raise forbidden("Akun ini belum terhubung ke organisasi")
    return user["org_id"]


def _member(doc) -> dict:
    return {
        "_id": str(doc["_id"]),
        "username": doc["username"],
        "email": doc.get("email"),
        "role": doc.get("role"),
        "region": doc.get("region"),
        "is_active": doc.get("is_active", True),
        "must_change_password": bool(doc.get("must_change_password")),
    }


def _check_new_username(db, username):
    if not isinstance(username, str) or not USERNAME_RE.match(username):
        raise validation("Username 3-40 karakter: huruf, angka, titik, garis bawah, atau strip")
    if db.user.find_one({"username": username}):
        raise ApiError(409, "DUPLICATE", "Username sudah dipakai")


def _assignable(actor, role):
    if role not in ROLES:
        raise validation("Role tidak dikenal")
    if role == "superadmin" and actor.get("role") != "superadmin":
        raise forbidden("Hanya superadmin yang dapat memberi role superadmin")


# ------------------------------------------------------------------ members


@router.get("/members")
async def list_members(org_id: str | None = None, user: dict = Depends(require_role(*ADMIN_ROLES))):
    db = get_db()
    members = db.user.find({"org_id": _target_org(user, org_id)}).sort("username", 1)
    return get_response(True, "ok", [_member(m) for m in members])


def _load_member(db, user, member_id):
    member = db.user.find_one({"_id": _oid(member_id)})
    if member is None:
        raise not_found("Anggota tidak ditemukan")
    if user.get("role") != "superadmin" and member.get("org_id") != user.get("org_id"):
        raise not_found("Anggota tidak ditemukan")
    return member


@router.put("/members/{member_id}")
async def update_member(request: Request, member_id: str, body: dict = Body(...), user: dict = Depends(require_role(*ADMIN_ROLES))):
    db = get_db()
    member = _load_member(db, user, member_id)
    update = {}
    if "role" in body:
        _assignable(user, body["role"])
        if member["_id"] == user["_id"]:
            raise forbidden("Role Anda sendiri tidak dapat diubah")
        update["role"] = body["role"]
    if "is_active" in body:
        if member["_id"] == user["_id"]:
            raise forbidden("Akun Anda sendiri tidak dapat dinonaktifkan")
        update["is_active"] = bool(body["is_active"])
    if not update:
        raise validation("Tidak ada perubahan")
    if member.get("idp_sub"):  # Keycloak is the source of truth; the mirror follows
        if "role" in update:
            user_directory.set_role(member["idp_sub"], update["role"])
        if "is_active" in update:
            user_directory.set_active(member["idp_sub"], update["is_active"])
    db.user.update_one({"_id": member["_id"]}, {"$set": update})
    audit.record(db, request, user, "org.member_update", "user", member["_id"],
                 detail={**update, "username": member["username"],
                         "changed": {k: {"from": member.get(k), "to": v} for k, v in update.items()}},
                 org_id=member.get("org_id"))
    return get_response(True, "anggota diperbarui", _member({**member, **update}))


@router.delete("/members/{member_id}")
async def deactivate_member(request: Request, member_id: str, user: dict = Depends(require_role(*ADMIN_ROLES))):
    """Members are deactivated, not deleted, so their past corrections keep an author."""
    db = get_db()
    member = _load_member(db, user, member_id)
    if member["_id"] == user["_id"]:
        raise forbidden("Akun Anda sendiri tidak dapat dinonaktifkan")
    if member.get("idp_sub"):
        user_directory.set_active(member["idp_sub"], False)
    db.user.update_one({"_id": member["_id"]}, {"$set": {"is_active": False}})
    audit.record(db, request, user, "org.member_deactivate", "user", member["_id"],
                 detail={"username": member["username"]}, org_id=member.get("org_id"))
    return get_response(True, "anggota dinonaktifkan", None)


@router.post("/members/{member_id}/reset-password")
async def reset_member_password(request: Request, member_id: str, user: dict = Depends(require_role(*ADMIN_ROLES))):
    db = get_db()
    member = _load_member(db, user, member_id)
    if member.get("idp_sub"):
        user_directory.reset_password(member["idp_sub"])
        response = get_response(True, "email atur ulang password dikirim", None)
    else:
        response = get_response(True, "password sementara dibuat", {"temporary_password": set_temporary_password(db, member)})
    audit.record(db, request, user, "auth.password_reset", "user", member["_id"],
                 detail={"username": member["username"]}, org_id=member.get("org_id"))
    return response


# ------------------------------------------------------------------ invitations


@router.get("/invites")
async def list_invites(org_id: str | None = None, user: dict = Depends(require_role(*ADMIN_ROLES))):
    db = get_db()
    now = _now()
    invites = db.invites.find({"org_id": _target_org(user, org_id), "accepted_at": None}).sort("created_at", -1)
    return get_response(
        True,
        "ok",
        [
            {
                "_id": str(i["_id"]),
                "email_or_username": i["email_or_username"],
                "role": i["role"],
                "expires_at": i["expires_at"],
                "expired": _aware(i["expires_at"]) < now,
            }
            for i in invites
        ],
    )


@router.post("/invites")
async def create_invite(request: Request, body: dict = Body(...), user: dict = Depends(require_role(*ADMIN_ROLES))):
    db = get_db()
    target = str(body.get("email_or_username", "")).strip()
    role = body.get("role", "operator")
    if not target:
        raise validation("Email atau username wajib diisi")
    _assignable(user, role)
    if role == "superadmin":
        raise forbidden("Superadmin tidak diundang lewat organisasi")
    org_id = _target_org(user, body.get("org_id"))
    if AUTH_PROVIDER == "oidc":
        response = _invite_keycloak(db, user, org_id, target.lower(), role)
        audit.record(db, request, user, "org.invite_create", "user", response["data"]["_id"],
                     detail={"target": target.lower(), "role": role}, org_id=org_id)
        return response
    token = secrets.token_urlsafe(32)
    invite = {
        "org_id": org_id,
        "email_or_username": target,
        "role": role,
        "token_hash": _hash(token),
        "invited_by": user["_id"],
        "created_at": _now(),
        "expires_at": _now() + INVITE_TTL,
        "accepted_at": None,
    }
    invite_id = db.invites.insert_one(invite).inserted_id
    audit.record(db, request, user, "org.invite_create", "invite", invite_id, detail={"target": target, "role": role}, org_id=org_id)
    link = public_url(f"/accept-invite?token={token}")
    if EMAIL_RE.match(target):
        org = db.organizations.find_one({"_id": org_id}) or {}
        send_mail(target, "Undangan Seisra", f"Anda diundang ke {org.get('name', 'Seisra')}.\nBuka: {link}\n(Berlaku 72 jam)")
    return get_response(True, "undangan dibuat", {"_id": str(invite_id), "link": link, "expires_at": invite["expires_at"]})


def _invite_keycloak(db, actor, org_id, email, role):
    """oidc mode: the account is created in Keycloak right away and mirrored here."""
    if not EMAIL_RE.match(email):
        raise validation("Undangan Keycloak memakai email")
    org = db.organizations.find_one({"_id": org_id}, {"slug": 1}) or {}
    idp_sub = user_directory.invite(org.get("slug"), email, role)
    member = {
        "username": email,
        "email": email,
        "role": role,
        "org_id": org_id,
        "idp": "oidc",
        "idp_sub": idp_sub,
        "is_active": True,
        "invited_by": actor["_id"],
        "region": "Indonesia",
        "modules": [],
        "stations": [],
        "disable_stations": [],
        "created_at": _now(),
    }
    member["_id"] = db.user.insert_one(member).inserted_id
    return get_response(True, "akun dibuat, email aktivasi dikirim", _member(member))


@router.delete("/invites/{invite_id}")
async def revoke_invite(request: Request, invite_id: str, user: dict = Depends(require_role(*ADMIN_ROLES))):
    db = get_db()
    query = {"_id": _oid(invite_id), "accepted_at": None}
    if user.get("role") != "superadmin":
        query["org_id"] = user.get("org_id")
    invite = db.invites.find_one_and_delete(query)
    if invite is None:
        raise not_found("Undangan tidak ditemukan")
    audit.record(db, request, user, "org.invite_revoke", "invite", invite["_id"], org_id=invite.get("org_id"),
                 detail={"target": invite.get("email_or_username"), "role": invite.get("role")})
    return get_response(True, "undangan dibatalkan", None)


@public_router.post("/accept-invite", dependencies=[Depends(local_auth_only)])
async def accept_invite(request: Request, body: dict = Body(...)):
    db = get_db()
    invite = db.invites.find_one({"token_hash": _hash(str(body.get("token", "")))})
    if invite is None or invite.get("accepted_at") or _aware(invite["expires_at"]) < _now():
        raise ApiError(400, "INVITE_INVALID", "Undangan tidak valid atau sudah kedaluwarsa")
    username = body.get("username")
    _check_new_username(db, username)
    check_password_policy(body.get("password"), username)
    target = invite["email_or_username"]
    user = {
        "username": username,
        "password": get_password_hash(pwd_context, body["password"]),
        "email": target if EMAIL_RE.match(target) else None,
        "region": body.get("region") or "Indonesia",
        "role": invite["role"],
        "org_id": invite["org_id"],
        "is_active": True,
        "must_change_password": False,
        "invited_by": invite["invited_by"],
        "modules": [],
        "stations": [],
        "disable_stations": [],
        "created_at": _now(),
    }
    db.user.insert_one(user)
    db.invites.update_one({"_id": invite["_id"]}, {"$set": {"accepted_at": _now()}})
    audit.record(db, request, user, "org.invite_accept", "invite", invite["_id"], detail={"role": invite["role"]})
    return get_response(True, "akun dibuat, silakan masuk", {"username": username})


# ------------------------------------------------------------------ settings


@router.get("/settings")
async def get_settings(user: dict = Depends(get_current_user)):
    org = get_db().organizations.find_one({"_id": _target_org(user)})
    if org is None:
        raise not_found("Organisasi tidak ditemukan")
    return get_response(True, "ok", {"_id": str(org["_id"]), "name": org["name"], "settings": org.get("settings", {})})


@router.put("/settings")
async def update_settings(request: Request, body: dict = Body(...), user: dict = Depends(require_role(*ADMIN_ROLES))):
    db = get_db()
    org_id = _target_org(user, body.get("org_id"))
    update = {}
    if "name" in body:
        name = str(body["name"]).strip()
        if not 2 <= len(name) <= 120:
            raise validation("Nama organisasi 2-120 karakter")
        update["name"] = name
    settings = body.get("settings") or {}
    if "workbench_max_credits_per_run" in settings:
        value = settings["workbench_max_credits_per_run"]
        if not isinstance(value, int) or value < 0:
            raise validation("Batas kredit per run harus bilangan bulat ≥ 0")
        update["settings.workbench_max_credits_per_run"] = value
    if "fallback_station_ids" in settings:
        ids = settings["fallback_station_ids"]
        if not isinstance(ids, list) or len(ids) > 5:
            raise validation("Maksimal 5 stasiun prioritas")
        update["settings.fallback_station_ids"] = [_oid(i, "station_id") for i in ids]
    if not update:
        raise validation("Tidak ada perubahan")
    before = db.organizations.find_one_and_update({"_id": org_id}, {"$set": update}) or {}

    def old(key):
        return before.get("settings", {}).get(key[9:]) if key.startswith("settings.") else before.get(key)

    changed = {k: {"from": old(k), "to": v} for k, v in update.items() if old(k) != v}
    audit.record(db, request, user, "org.settings_update", "organization", org_id, org_id=org_id, detail={"changed": changed})
    return get_response(True, "pengaturan disimpan", None)


# ------------------------------------------------------------------ self-signup


@public_router.post("/signup", dependencies=[Depends(local_auth_only)])
async def signup(request: Request, body: dict = Body(...)):
    if os.getenv("ALLOW_SELF_SIGNUP", "false").lower() != "true":
        raise not_found()
    db = get_db()
    org_name = str(body.get("org_name", "")).strip()
    email = str(body.get("email", "")).strip().lower()
    if not 2 <= len(org_name) <= 120:
        raise validation("Nama organisasi 2-120 karakter")
    if not EMAIL_RE.match(email):
        raise validation("Email tidak valid")
    if db.user.find_one({"email": email}):  # PRD BR8: one free organization per email
        raise ApiError(409, "DUPLICATE", "Email sudah terdaftar")
    _check_new_username(db, body.get("username"))
    check_password_policy(body.get("password"), body.get("username"))

    org = create_org(db, org_name)
    token = secrets.token_urlsafe(32)
    created = db.user.insert_one(
        {
            "username": body["username"],
            "password": get_password_hash(pwd_context, body["password"]),
            "email": email,
            "email_verified": False,
            "verify_token_hash": _hash(token),
            "verify_expires_at": _now() + VERIFY_TTL,
            "region": body.get("region") or "Indonesia",
            "role": "org_admin",
            "org_id": org["_id"],
            "is_active": True,
            "must_change_password": False,
            "modules": [],
            "stations": [],
            "disable_stations": [],
            "created_at": _now(),
        }
    )
    audit.record(db, request, {"_id": created.inserted_id, "username": body["username"]}, "org.signup",
                 "organization", org["_id"], org_id=org["_id"], detail={"name": org_name})
    link = public_url(f"/verify-email?token={token}")
    send_mail(email, "Verifikasi email Seisra", f"Selesaikan pendaftaran {org_name}: {link}\n(Berlaku 48 jam)")
    return get_response(True, "periksa email untuk verifikasi", None)


@public_router.post("/verify-email", dependencies=[Depends(local_auth_only)])
async def verify_email(body: dict = Body(...)):
    db = get_db()
    user = db.user.find_one({"verify_token_hash": _hash(str(body.get("token", "")))})
    if user is None or _aware(user.get("verify_expires_at")) < _now():
        raise ApiError(400, "TOKEN_INVALID", "Tautan verifikasi tidak valid atau sudah kedaluwarsa")
    db.user.update_one(
        {"_id": user["_id"]},
        {"$set": {"email_verified": True}, "$unset": {"verify_token_hash": "", "verify_expires_at": ""}},
    )
    return get_response(True, "email terverifikasi, silakan masuk", None)
