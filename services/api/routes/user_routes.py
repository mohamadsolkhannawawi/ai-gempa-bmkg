from utils.audit import AuditedRoute
from fastapi import APIRouter, Depends, status, Request, File, Form, UploadFile
from auth import get_current_user, local_auth_only
from fastapi.exceptions import HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from configuration.database import get_database_connection
from dotenv import load_dotenv
from utils import audit
from services.user_service import user_register_service
from services.user_service import user_login_service
from services.user_service import user_update_password_service
from services.user_service import user_reset_password_service
from services.user_service import user_get_detail_service
from services.user_service import user_get_all_service
from services.user_service import user_get_detail_me_service
from repositories.user_repository import user_find_by_username_repository
import os
from bson import ObjectId
from services.station_service import station_add_to_user_service

# exception and validation


origins = ["*"]

load_dotenv("./.env")
SSH_HOST = os.getenv("ssh_host")
SSH_PORT = int(os.getenv("ssh_port"))
SSH_USERNAME = os.getenv("ssh_username")
SSH_PASSWORD = os.getenv("ssh_password")
MONGO_HOST = os.getenv("database_host")
MONGO_DB = os.getenv("database_name")
LOCAL_BIND_PORT = int(os.getenv("database_port"))
REMOTE_BIND_PORT = int(os.getenv("database_port"))

db = get_database_connection(
    SSH_HOST,
    SSH_PORT,
    SSH_USERNAME,
    SSH_PASSWORD,
    MONGO_HOST,
    MONGO_DB,
    LOCAL_BIND_PORT,
    REMOTE_BIND_PORT,
)
router = APIRouter(prefix="/api/v1/user", route_class=AuditedRoute)




################################## GET ALL SERVER ##################################
@router.post("/login", dependencies=[Depends(local_auth_only)])
async def user_login(
    request: Request,
):

    req_info = await request.json()

    username = req_info["username"]
    password = req_info["password"]

    response = user_login_service(db, username, password, request)

    return response


@router.post("/register", dependencies=[Depends(local_auth_only)])
async def user_register(
    request: Request,
    current_user: dict = Depends(get_current_user),
    # db: Session = Depends(get_database_session),
):
    req_info = await request.json()

    username = req_info["username"]
    password = req_info["password"]
    region = req_info["region"]

    response = user_register_service(
        db, username, password, region, current_user, req_info.get("org_id"), req_info.get("role", "operator")
    )

    return response


################################## GET ALL SERVER ##################################
@router.put("/updatepassword", dependencies=[Depends(local_auth_only)])
async def user_update_password(
    request: Request, current_user: dict = Depends(get_current_user)
):

    req_info = await request.json()

    user_id = req_info["user_id"]
    old_password = req_info["old_password"]
    new_password = req_info["new_password"]

    response = user_update_password_service(
        db, user_id, old_password, new_password, current_user
    )
    audit.record(db, request, current_user, "auth.password_change", "user", user_id,
                 "success" if response["status"] else "failure")

    return response


@router.put("/resetpassword", dependencies=[Depends(local_auth_only)])
async def user_reset_password(
    request: Request, current_user: dict = Depends(get_current_user)
):

    req_info = await request.json()

    user_id = req_info["user_id"]

    response = user_reset_password_service(db, user_id, current_user)
    target = db.user.find_one({"_id": ObjectId(user_id)}, {"org_id": 1}) if ObjectId.is_valid(user_id) else None
    audit.record(db, request, current_user, "auth.password_reset", "user", user_id,
                 "success" if response["status"] else "failure", org_id=(target or {}).get("org_id"))

    return response


@router.get("/me")
async def user_get_detail(current_user: dict = Depends(get_current_user)):

    response = user_get_detail_me_service(db, current_user)

    return response


@router.get("/getdetail")
async def user_get_detail(
    request: Request, current_user: dict = Depends(get_current_user)
):

    req_info = request.query_params

    user_id = req_info["user_id"]

    response = user_get_detail_service(db, user_id, current_user)

    return response


@router.get("/getall")
async def user_get_all(request: Request, current_user: dict = Depends(get_current_user)):
    if current_user.get("role") != "superadmin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="superadmin only")
    req_info = request.query_params
    
    page = req_info.get("page")
    limit = req_info.get("limit")
    keyword = req_info.get("q")
    
    page = 1 if page is None else int(page)
    limit = 10 if limit is None else int(limit)
    
    response = user_get_all_service(db, page, limit, keyword)

    return response


################################## GET ALL SERVER ##################################
@router.put("/station")
async def station_add_to_user(
    request: Request, current_user: dict = Depends(get_current_user)
):
    if current_user.get("role") != "superadmin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="superadmin only")

    req_info = await request.json()

    user_id = req_info["user_id"]
    station_id = req_info["station_id"]

    response = station_add_to_user_service(db, user_id, station_id)

    return response
