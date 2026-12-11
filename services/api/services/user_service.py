import logging
import os
import secrets
from bson import ObjectId
from repositories.user_repository import user_register_repository
from services.org_service import ensure_default_org, org_summary
from repositories.user_repository import user_find_by_username_repository
from repositories.user_repository import user_find_by_id_repository
from repositories.user_repository import user_update_by_id_repository
from repositories.user_repository import user_find_all_repository
from utils import audit
from utils.errors import ApiError, validation
from utils.util import get_response
from utils.util import verify_password
from utils.util import convert_object_id

from passlib.context import CryptContext
from utils.util import get_password_hash
from utils.util import verify_password
from datetime import datetime, timedelta, timezone
from pymongo import ReturnDocument, database

from jose import jwt, JWTError

from datetime import datetime, timedelta
import json

# run the following on terminal to generate a secret key
# openssl rand -hex 32
SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "")
if not SECRET_KEY:
    raise RuntimeError("JWT_SECRET_KEY is not set (see .env.example)")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24


pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")


def create_access_token(data: dict, expires_delta: timedelta):
    to_encode = data.copy()
    expire = datetime.utcnow() + expires_delta
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


LOGIN_WARN_AFTER = 3
LOGIN_MAX_FAILURES = 5
LOCK_DURATION = timedelta(minutes=15)


def _locked():
    return ApiError(403, "ACCOUNT_LOCKED", "Akun dikunci sementara karena terlalu banyak percobaan gagal. Coba lagi dalam 15 menit.")


def _login_failed(db, request, username, user_data):
    """Count a failure per username (known or not, so the answers never reveal which) and raise."""
    attempts = db.login_attempts.find_one_and_update(
        {"_id": username}, {"$inc": {"failed": 1}, "$set": {"updated_at": datetime.now(timezone.utc)}},
        upsert=True, return_document=ReturnDocument.AFTER,
    )
    failed = attempts["failed"]
    actor = user_data or {"username": username}
    if failed >= LOGIN_MAX_FAILURES:
        db.login_attempts.update_one({"_id": username}, {"$set": {"failed": 0, "locked_until": datetime.now(timezone.utc) + LOCK_DURATION}})
        audit.record(db, request, actor, "auth.login", "user", actor.get("_id"), "failure", {"reason": "locked", "failed": failed})
        raise _locked()
    audit.record(db, request, actor, "auth.login", "user", actor.get("_id"), "failure", {"reason": "invalid_credentials", "failed": failed})
    message = "Username atau password salah"
    if failed >= LOGIN_WARN_AFTER:
        message += f". Sisa {LOGIN_MAX_FAILURES - failed} percobaan sebelum akun dikunci 15 menit"
    raise ApiError(401, "INVALID_CREDENTIALS", message)


def user_login_service(db, username, password, request=None):
    username = str(username)
    attempts = db.login_attempts.find_one({"_id": username}) or {}
    locked_until = attempts.get("locked_until")
    if locked_until and locked_until.replace(tzinfo=timezone.utc) > datetime.now(timezone.utc):
        audit.record(db, request, {"username": username}, "auth.login", result="failure", detail={"reason": "locked"})
        raise _locked()

    user_data = user_find_by_username_repository(db, username)
    # Same answer for unknown user and wrong password, so usernames cannot be probed
    if user_data is None or not user_data.get("password"):
        pwd_context.dummy_verify()  # same work as a real check, so timing does not tell either
        _login_failed(db, request, username, None)
    if not verify_password(pwd_context, password, user_data["password"]):
        _login_failed(db, request, username, user_data)
    if user_data.get("is_active") is False:
        audit.record(db, request, user_data, "auth.login", "user", user_data["_id"], "failure", {"reason": "disabled"})
        raise ApiError(403, "ACCOUNT_DISABLED", "Akun ini dinonaktifkan oleh admin organisasi")
    if user_data.get("email_verified") is False:
        audit.record(db, request, user_data, "auth.login", "user", user_data["_id"], "failure", {"reason": "email_not_verified"})
        raise ApiError(403, "EMAIL_NOT_VERIFIED", "Email belum diverifikasi")
    db.login_attempts.delete_one({"_id": username})
    return issue_login(db, request, user_data)


def issue_login(db, request, user_data, detail=None):
    """Record a successful sign-in and return the app's own access token (password and SSO)."""
    db.user.update_one({"_id": user_data["_id"]}, {"$set": {"last_login_at": datetime.now(timezone.utc)}})
    audit.record(db, request, user_data, "auth.login", "user", user_data["_id"], detail=detail)

    org_id = user_data.get("org_id")
    access_token = create_access_token(
        data={
            "sub": user_data["username"],
            "user_id": str(user_data["_id"]),
            "org_id": str(org_id) if org_id else None,
            "role": user_data.get("role"),
        },
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    )

    user_login_data = {
        "id": str(user_data["_id"]),
        "username": user_data["username"],
        "region": user_data.get("region"),
        "role": user_data.get("role"),
        "must_change_password": bool(user_data.get("must_change_password")),
        "access_token": access_token,
    }
    return get_response(True, "user login successfully", user_login_data)


def user_register_service(db, username, password, region, current_user, org_id=None, role="operator"):

    if current_user["role"] != "superadmin":
        return get_response(
            False,
            "cannot register new user",
            None,
            # user_register_data
        )
    if role not in ("superadmin", "org_admin", "operator", "viewer"):
        return get_response(False, "unknown role", None)

    user_data = user_find_by_username_repository(db, username)
    if user_data != None:
        return get_response(False, "user already exist", None)

    check_password_policy(password, username)
    if org_id is None:
        org_id = ensure_default_org(db)["_id"]
    password = get_password_hash(pwd_context, password)
    user_register_status, user_register_data = user_register_repository(
        db, username, password, region, ObjectId(org_id), role
    )

    if user_register_status:
        return get_response(
            True,
            "user register successfully",
            None,
            # user_register_data
        )

    return get_response(False, "user register failed", None)


def user_update_password_service(db, user_id, old_password, new_password, current_user):

    try:

        if str(current_user["_id"]) != user_id:
            return get_response(
                False,
                "cannot update password",
                None,
                # user_register_data
            )

        user_data = user_find_by_id_repository(db, user_id=user_id)

        if user_data == None:
            return get_response(False, "cannot update password", None)

        if not verify_password(pwd_context, old_password, user_data["password"]):
            return get_response(False, "please check your credentials", None)

        check_password_policy(new_password, user_data["username"])
        change_password(db, user_data, new_password)
        return get_response(True, "update password success", None)
    except ApiError:
        raise
    except Exception:
        logging.exception("update password failed")
        return get_response(False, "update password failed", None)


PASSWORD_HISTORY = 3


def check_password_policy(password, username=None):
    """Local-mode password rule (same as the Keycloak realm policy): at least 8 characters,
    one letter and one digit, and not the username."""
    if not isinstance(password, str) or len(password) < 8:
        raise validation("Password minimal 8 karakter")
    if not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
        raise validation("Password harus berisi huruf dan angka")
    if username and str(username).lower() in password.lower():
        raise validation("Password tidak boleh sama dengan atau memuat username")


def change_password(db, user, new_password, must_change=False):
    """Set a new password unless it is the current one or one of the last 3 (`password_history`)."""
    old_hashes = [h for h in [user.get("password"), *user.get("password_history", [])] if h]
    if any(verify_password(pwd_context, new_password, h) for h in old_hashes):
        raise validation(f"Password tidak boleh sama dengan password saat ini atau {PASSWORD_HISTORY} password sebelumnya")
    db.user.update_one(
        {"_id": user["_id"]},
        {"$set": {"password": get_password_hash(pwd_context, new_password), "must_change_password": must_change,
                  "password_history": old_hashes[:PASSWORD_HISTORY]}},
    )


def set_temporary_password(db, user) -> str:
    """Give `user` a random password that must be changed at the next login (F1.6)."""
    temporary_password = secrets.token_urlsafe(9)  # shown once to the admin
    change_password(db, user, temporary_password, must_change=True)
    return temporary_password


def user_reset_password_service(db, user_id, current_user):

    try:

        if str(current_user["role"]) != "superadmin":
            return get_response(
                False,
                "cannot reset password",
                None,
                # user_register_data
            )

        user_data = user_find_by_id_repository(db, user_id=user_id)

        if user_data == None:
            return get_response(False, "cannot reset password", None)

        temporary_password = set_temporary_password(db, user_data)
        return get_response(True, "reset password success", {"temporary_password": temporary_password})
    except Exception:
        logging.exception("reset password failed")
        return get_response(False, "reset password failed", None)


def user_get_detail_me_service(db, current_user):

    user_data = user_find_by_id_repository(db, user_id=str(current_user["_id"]))

    if user_data != None:
        org_id = user_data.get("org_id")  # read before convert_object_id turns it into a string
        json_str = convert_object_id(user_data)
        json_str.pop("password", None)
        json_str["must_change_password"] = bool(user_data.get("must_change_password"))
        # DESIGN §4.3: user fields stay at the top level; organization, plan, credits and
        # pipeline are added next to them.
        org = db.organizations.find_one({"_id": org_id}) if org_id else None
        json_str["org"] = org_summary(org)
        if json_str.get("role") != "superadmin" and org_id is not None:
            # the pages filter "my stations" by this list: the organization's enabled stations
            from services.org_service import org_station_ids

            json_str["stations"] = org_station_ids(db, org_id)
        json_str.update(account_summary(db, org))
        return get_response(True, "get user detail success", json_str)

    return get_response(False, "cannot get user detail", None)


def account_summary(db, org) -> dict:
    """Plan, credits and pipeline of an organization for /user/me (filled by billing_service)."""
    if org is None:
        return {"plan": None, "credits": None, "pipeline": None}
    from services.billing_service import org_account_summary

    return org_account_summary(db, org["_id"])


def user_get_detail_service(db, user_id, current_user):

    if str(current_user["role"]) != "superadmin":
        return get_response(
            False,
            "cannot get user",
            None,
            # user_register_data
        )

    user_data = user_find_by_id_repository(db, user_id=user_id)

    if user_data != None:
        json_str = convert_object_id(user_data)
        json_str["password"] = ""
        del json_str["password"]
        return get_response(True, "get user detail success", json_str)

    return get_response(False, "cannot get user detail", None)


def user_get_all_service(db: database.Database, page: int, limit: int, keyword: str | None):
    user_datas, total = user_find_all_repository(db, page, limit, keyword)

    if user_datas != None:
        datas = []
        for user_data in user_datas:
            user_data = convert_object_id(user_data)
            user_data["password"] = ""
            del user_data["password"]
            datas.append(user_data)
        return get_response(
            True, "get user all success", {"users": datas, "total": total}
        )
    return get_response(False, "cannot get user detail", None)
