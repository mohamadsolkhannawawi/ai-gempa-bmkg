from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError, FastAPIError, HTTPException, WebSocketRequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.concurrency import iterate_in_threadpool
from datetime import date,timedelta
from dotenv import load_dotenv
from sqlalchemy.orm import Session
from fastapi.middleware.cors import CORSMiddleware
import routes.origin_routes
from utils.util import my_random_string

import routes.user_routes
import routes.station_routes
import routes.event_routes
import routes.map_view_routes
import routes.arrival_routes
import routes.cluster_routes
import routes.magnitude_routes
import routes.pick_routes
import routes.config_routes
import routes.origin_routes
import routes.wadati_routes
import routes.arrival_katalog_routes
import routes.pipeline_routes
import routes.org_routes
import routes.auth_routes
import routes.billing_routes
import routes.station_org_routes
import routes.run_routes

import uvicorn
import datetime
import time
import logging
import os


load_dotenv()
app = FastAPI()
# User.Base.metadata.create_all(bind=engine)
# T24Forecast.Base.metadata.create_all(bind=engine)
# User.Base.metadata.create_all(bind=engine)

# The dashboard calls the API on its own origin (nginx / Vite proxy), so cross-origin access
# is off unless CORS_ORIGINS lists trusted origins.
origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(routes.user_routes.router)
app.include_router(routes.station_routes.router)
app.include_router(routes.event_routes.router)
app.include_router(routes.map_view_routes.router)
app.include_router(routes.arrival_routes.router)
app.include_router(routes.cluster_routes.router)
app.include_router(routes.magnitude_routes.router)
app.include_router(routes.pick_routes.router)
app.include_router(routes.config_routes.router)
app.include_router(routes.origin_routes.router)
app.include_router(routes.wadati_routes.router)
app.include_router(routes.arrival_katalog_routes.router)
app.include_router(routes.pipeline_routes.router)
app.include_router(routes.org_routes.router)
app.include_router(routes.org_routes.public_router)
app.include_router(routes.auth_routes.router)
app.include_router(routes.billing_routes.router)
app.include_router(routes.billing_routes.admin_router)
app.include_router(routes.station_org_routes.router)  # after station_routes: legacy exact paths match first
app.include_router(routes.run_routes.router)



@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    content = {
        "status": False,
        "success": False,
        "code": getattr(exc, "code", exc.status_code),  # ApiError carries a string code
        "message": str(exc.detail),
    }
    if getattr(exc, "extra", None) is not None:
        content["detail"] = exc.extra
    return JSONResponse(
        status_code=exc.status_code,
        headers=getattr(exc, "headers", None),
        content=jsonable_encoder(content),
    )

@app.exception_handler(500)
async def internal_server_error(request: Request, exc: Exception):
    logging.error("unhandled error on %s", request.url.path, exc_info=exc)
    return JSONResponse(
        status_code=500,
        content={"status": False, "success": False, "code": "INTERNAL_ERROR", "message": "Terjadi kesalahan pada server"},
    )

@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response_body = [chunk async for chunk in response.body_iterator]
    response.body_iterator = iterate_in_threadpool(iter(response_body))

    today = date.today()
    today_date = today.strftime("%d-%b-%Y")
    trace_id = my_random_string()
    log = "\n"+ str(datetime.datetime.now()) +" Request "+trace_id+" : "+ request.url._url+", "+request.method+", "+ request.client.host+ ", "+str(request.headers.get('User-Agent'))
    log += "\n"+ str(datetime.datetime.now()) +" Response "+trace_id+" : "+ b"".join(response_body).decode(errors="replace")  # 204 responses have no body
    log += "\n"+ str(datetime.datetime.now()) +" Response Time "+trace_id+" : "+ str(int(process_time*1000))+"\n"
    # log += "\nTimestamp "+trace_id+" : "+ str(datetime.datetime.now())+"\n"
    os.makedirs('./logs', exist_ok=True)
    logging.basicConfig(filename="./logs/logs_controller_module_"+str(today_date)+".log", level=logging.INFO)
    # logging.info(log)

  
    return response


@app.get("/")
async def hello_world():
    return {"message": "Hello, this is controller module backend!"}


#executor main
if __name__ == "__main__":
    # uvicorn.run(app, host="127.0.0.1", port=9090)
    uvicorn.run('main:app', reload=True, port=9090)