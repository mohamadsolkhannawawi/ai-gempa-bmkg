import os
from fastapi import APIRouter, Depends, status, Request, Form, UploadFile, File
from fastapi.exceptions import HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from service.record_stream_service import get_record_stream_api_service
from service.record_stream_service import get_record_stream_kafka_service

#exception and validation



origins = ["*"]





router = APIRouter(
    prefix ="/api/v1/recordstream"
)

################################## USER GET ALL USER ##################################
@router.get("/get")
async def get_all_open_method(
        request:Request,
        # db: Session = Depends(get_database_session),
        # current_user: User = Depends(get_current_user)
    ):
    params = request.query_params
    print(params)
    year = params["year"]
    network = params["network"]
    station = params["station"]
    location = params["location"]
    channel = params["channel"]
    sds_type = params["sds_type"]
    doy = params["doy"]
    starttime = params["starttime"]
    endtime = params["endtime"]

    response = await get_record_stream_api_service(
        year,
        network,
        station,
        location,
        channel,
        sds_type,
        doy,
        starttime,
        endtime
    )
    return response


