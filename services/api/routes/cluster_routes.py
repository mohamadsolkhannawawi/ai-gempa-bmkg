from utils.audit import AuditedRoute
from fastapi import APIRouter, Depends, status, Request,  File, Form, UploadFile
from auth import get_current_user
from auth.scope import scoped
from fastapi.exceptions import HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from configuration.database import get_database_connection
from dotenv import load_dotenv

from services.cluster_service import cluster_get_all_service
from services.cluster_service import cluster_get_detail_service
from services.cluster_service import cluster_update_service

from repositories.user_repository import user_find_by_username_repository
import os

#exception and validation


origins = ["*"]

load_dotenv("./.env")
SSH_HOST = os.getenv('ssh_host')
SSH_PORT = int(os.getenv('ssh_port'))
SSH_USERNAME = os.getenv('ssh_username')
SSH_PASSWORD = os.getenv('ssh_password')
MONGO_HOST = os.getenv('database_host')
MONGO_DB = os.getenv('database_name')
LOCAL_BIND_PORT = int(os.getenv('database_port'))
REMOTE_BIND_PORT = int(os.getenv('database_port'))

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
router = APIRouter(prefix="/api/v1/cluster", route_class=AuditedRoute)




@router.get("/getdetail")
async def cluster_get_by_detail(
        request: Request,
        current_user: dict = Depends(get_current_user)
        # db: Session = Depends(get_database_session),
    ):
    req_info = request.query_params

    cluster_id = req_info["cluster_id"]

    response = cluster_get_detail_service(
        scoped(db, current_user),
        cluster_id,
        current_user)
    
    return response

@router.get("/getall")
async def cluster_get_all(
        current_user: dict = Depends(get_current_user)
        # db: Session = Depends(get_database_session),
    ):

    response = cluster_get_all_service(
        scoped(db, current_user),
        current_user)
    
    return response



################################## GET ALL SERVER ##################################
@router.put("/update")
async def cluster_update(
        request: Request,
        current_user: dict = Depends(get_current_user)
    ):

    req_info = await request.json()

    cluster_id =  req_info["cluster_id"]
    origin_time = req_info["origin_time"]

    response = cluster_update_service(
        scoped(db, current_user), 
        cluster_id,
        origin_time,
    )
    
    return response

