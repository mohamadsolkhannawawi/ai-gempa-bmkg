from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError, FastAPIError, HTTPException, WebSocketRequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from starlette.exceptions import HTTPException as StarletteHTTPException
from dotenv import load_dotenv
from sqlalchemy.orm import Session
from fastapi.middleware.cors import CORSMiddleware
import routes.origin_routes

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
import routes.platform_routes

from configuration.database import get_db
from utils import audit

import uvicorn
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
app.include_router(routes.platform_routes.router)
app.include_router(routes.platform_routes.weather_router)



# Login refusals (locked, disabled, unverified) are audited by the login handler itself.
DENIAL_AUDITED_ELSEWHERE = {"/api/v1/user/login", "/api/v1/auth/sso/exchange"}


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    if exc.status_code == 403 and request.url.path not in DENIAL_AUDITED_ELSEWHERE:
        # every refused access lands in audit_log, so the Log Audit page reports it
        audit.record(get_db(), request, getattr(request.state, "user", None), "access.denied",
                     object_type="endpoint", object_id=f"{request.method} {request.url.path}",
                     result="failure", detail={"code": str(getattr(exc, "code", exc.detail))})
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

@app.get("/")
async def hello_world():
    return {"message": "Hello, this is controller module backend!"}


#executor main
if __name__ == "__main__":
    # uvicorn.run(app, host="127.0.0.1", port=9090)
    uvicorn.run('main:app', reload=True, port=9090)