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
from utils.errors import ApiError
from utils.util import get_response
from utils.util import verify_password
from utils.util import convert_object_id

from passlib.context import CryptContext
from utils.util import get_password_hash
from utils.util import verify_password
from datetime import datetime, timedelta
from pymongo import database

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


def user_login_service(db, username, password):

    user_data = user_find_by_username_repository(db, username)
    # Same answer for unknown user and wrong password, so usernames cannot be probed
    if user_data is None or not user_data.get("password") or not verify_password(pwd_context, password, user_data["password"]):
        raise ApiError(401, "INVALID_CREDENTIALS", "Username atau password salah")
    if user_data.get("is_active") is False:
        raise ApiError(403, "ACCOUNT_DISABLED", "Akun ini dinonaktifkan oleh admin organisasi")
    if user_data.get("email_verified") is False:
        raise ApiError(403, "EMAIL_NOT_VERIFIED", "Email belum diverifikasi")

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

        if len(new_password) < 8:
            return get_response(False, "password must have at least 8 characters", None)
        db.user.update_one(
            {"_id": user_data["_id"]},
            {"$set": {"password": get_password_hash(pwd_context, new_password), "must_change_password": False}},
        )
        return get_response(True, "update password success", None)
    except Exception:
        logging.exception("update password failed")
        return get_response(False, "update password failed", None)


def set_temporary_password(db, user) -> str:
    """Give `user` a random password that must be changed at the next login (F1.6)."""
    temporary_password = secrets.token_urlsafe(9)  # shown once to the admin
    db.user.update_one(
        {"_id": user["_id"]},
        {"$set": {"password": get_password_hash(pwd_context, temporary_password), "must_change_password": True}},
    )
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
