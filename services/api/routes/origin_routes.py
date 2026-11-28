from fastapi import APIRouter, Depends, status, Request,  File, Form, UploadFile
from fastapi.exceptions import HTTPException
from fastapi.security import OAuth2PasswordBearer
from passlib.context import CryptContext
from jose import jwt, JWTError
from sqlalchemy.orm import Session
from configuration.database import get_database_connection
from dotenv import load_dotenv


from services.origin_service import origin_get_detail_service
from services.origin_service import origin_commit_service
from services.origin_service import origin_psteoritical_service
from repositories.user_repository import user_find_by_username_repository

import os

#exception and validation
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")
SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "")
if not SECRET_KEY:
    raise RuntimeError("JWT_SECRET_KEY is not set (see .env.example)")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24


origins = ["*"]

load_dotenv("./.env")
SSH_HOST = os.getenv('ssh_host')
SSH_PORT = int(os.getenv('ssh_port') or 22)
SSH_USERNAME = os.getenv('ssh_username')
SSH_PASSWORD = os.getenv('ssh_password')
MONGO_HOST = os.getenv('database_host')
MONGO_DB = os.getenv('database_name')
LOCAL_BIND_PORT = int(os.getenv('database_port') or 27017)
REMOTE_BIND_PORT = int(os.getenv('database_port') or 27017)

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
router = APIRouter(
    prefix ="/api/v1/origin"
)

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
async def origin_get_by_detail(
        request: Request,
        current_user: dict = Depends(get_current_user)
        # db: Session = Depends(get_database_session),
    ):
    req_info = request.query_params

    origin_id = req_info["origin_id"]

    response = origin_get_detail_service(
        db,
        origin_id,
        current_user)
    
    return response

################################## GET ALL SERVER ##################################
@router.put("/origincommit")
async def origin_commit(
        request: Request,
        current_user: dict = Depends(get_current_user)
    ):

    req_info = await request.json()

    origin_id = req_info["origin_id"]

    response = await origin_commit_service(
        origin_id,
        str(current_user['_id'])
    )
    
    return response

@router.post("/psteoritical")
async def origin_psteoritical(
        request: Request,
        current_user: dict = Depends(get_current_user)
    ):

    req_info = await request.json()

    eq_origin_time = req_info["eq_origin_time"]
    eq_lat = req_info["eq_lat"]
    eq_lon = req_info["eq_lon"]
    eq_depth = req_info["eq_depth"]
    sta_lat = req_info["sta_lat"]
    sta_lon = req_info["sta_lon"]

    response = origin_psteoritical_service(
        eq_origin_time,
        eq_lat,
        eq_lon,
        eq_depth,
        sta_lat,
        sta_lon,
        str(current_user['_id'])
    )
    
    return response