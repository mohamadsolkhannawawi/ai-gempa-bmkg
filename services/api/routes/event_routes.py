from fastapi import APIRouter, Depends, status, Request, File, Form, UploadFile
from fastapi.exceptions import HTTPException
from fastapi.security import OAuth2PasswordBearer
from passlib.context import CryptContext
from jose import jwt, JWTError
from sqlalchemy.orm import Session
from configuration.database import get_database_connection
from dotenv import load_dotenv

from services.event_service import event_get_all_service
from services.event_service import event_get_arrival_list_service
from services.event_service import event_get_detail_service
from services.event_service import event_find_all_between_date_service
from services.event_service import event_update_service
from services.event_service import event_commit_service

from repositories.user_repository import user_find_by_username_repository
import os

# exception and validation
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")
SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "")
if not SECRET_KEY:
    raise RuntimeError("JWT_SECRET_KEY is not set (see .env.example)")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24


origins = ["*"]

load_dotenv("./.env")
SSH_HOST = os.getenv("ssh_host")
SSH_PORT = int(os.getenv("ssh_port") or 22)
SSH_USERNAME = os.getenv("ssh_username")
SSH_PASSWORD = os.getenv("ssh_password")
MONGO_HOST = os.getenv("database_host")
MONGO_DB = os.getenv("database_name")
LOCAL_BIND_PORT = int(os.getenv("database_port") or 27017)
REMOTE_BIND_PORT = int(os.getenv("database_port") or 27017)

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
router = APIRouter(prefix="/api/v1/event")


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    # db: Session = Depends(get_database_session)
):
    print(token)
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        expires = payload.get("exp")
        print("expired token", expires)
        if username is None:
            raise credentials_exception
        # token_data = TokenData(username=username)
    except JWTError:
        raise credentials_exception
    user = user_find_by_username_repository(db, username=username)

    if user is None:
        raise credentials_exception
    return user


@router.get("/getdetail")
async def event_get_by_detail(
    request: Request,
    current_user: dict = Depends(get_current_user),
    # db: Session = Depends(get_database_session),
):
    req_info = request.query_params

    event_id = req_info["event_id"]

    response = event_get_detail_service(db, event_id, current_user)

    return response


@router.get("/getall")
async def event_get_all(
    request: Request,
    current_user: dict = Depends(get_current_user),
    # db: Session = Depends(get_database_session),
):

    req_info = request.query_params

    page = req_info["page"]
    total_per_page = req_info["total_per_page"]
    start_date = req_info["start_date"]
    end_date = req_info["end_date"]

    response = event_get_all_service(
        db, page, total_per_page, start_date, end_date, current_user
    )

    return response


@router.get("/geteventarrivallist")
async def event_arrival_list(
    request: Request,
    current_user: dict = Depends(get_current_user),
    # db: Session = Depends(get_database_session),
):
    req_info = request.query_params

    event_id = req_info["event_id"]

    response = event_get_arrival_list_service(db, event_id, current_user)

    return response


# @router.get("/getall")
# async def event_get_all(
#         request: Request,
#         current_user: dict = Depends(get_current_user)
#         # db: Session = Depends(get_database_session),
#     ):

#     req_info = request.query_params

#     page = req_info["page"]
#     total_per_page = req_info["total_per_page"]

#     response = event_get_all_service(
#         db,
#         page,
#         total_per_page,
#         current_user)

#     return response


@router.get("/getbybetweendate")
async def event_get_between_date(
    request: Request,
    current_user: dict = Depends(get_current_user),
    # db: Session = Depends(get_database_session),
):

    req_info = request.query_params

    start_date = req_info["start_date"]
    end_date = req_info["end_date"]

    response = event_find_all_between_date_service(
        db,
        start_date,
        end_date,
    )

    return response


################################## GET ALL SERVER ##################################
@router.put("/update")
async def event_update(
    request: Request, current_user: dict = Depends(get_current_user)
):

    req_info = await request.json()

    event_id = req_info["event_id"]
    station_id = req_info["station_id"]
    phase = req_info["phase"]
    timestamp = req_info["timestamp"]

    response = event_update_service(db, event_id, station_id, phase, timestamp)

    return response


################################## GET ALL SERVER ##################################
@router.put("/commit")
async def event_update(
    request: Request, current_user: dict = Depends(get_current_user)
):

    req_info = await request.json()

    arrival_list = req_info["arrival_list"]
    event_id = req_info["event_id"]
    origin_id = req_info["origin_id"]

    response = await event_commit_service(
        arrival_list, event_id, origin_id, str(current_user["_id"])
    )

    return response
