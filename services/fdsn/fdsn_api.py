from fastapi import FastAPI, Depends, File, Form, UploadFile, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError, FastAPIError, HTTPException, WebSocketRequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from starlette.exceptions import HTTPException as StarletteHTTPException
from dotenv import load_dotenv
from sqlalchemy.orm import Session
from fastapi.middleware.cors import CORSMiddleware




import routes.fdsn_route


import uvicorn
import logging
import os



load_dotenv()
app = FastAPI()
# User.Base.metadata.create_all(bind=engine)
# T24Forecast.Base.metadata.create_all(bind=engine)
# User.Base.metadata.create_all(bind=engine)

# Read-only public data: any origin may read it, but never with cookies/credentials.
origins = ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(routes.fdsn_route.router)




#exception and validation



@app.exception_handler(WebSocketRequestValidationError)
async def validation_exception_handler(request: Request, exc: WebSocketRequestValidationError):
    return JSONResponse(
        status_code=exc.status_code,
        content=jsonable_encoder({"success": False,
            "code": 404,
            "message" : str(exc.detail),
        }),
    )

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content=jsonable_encoder({"success": False,
            "code": 404,
            "message" : str(exc.detail),
        }),
    )

@app.exception_handler(500)
async def internal_server_error(request: Request, exc: Exception):
    logging.error("unhandled error on %s", request.url.path, exc_info=exc)
    return JSONResponse(
        status_code=500,
        content=jsonable_encoder({"success": False,
            "code": 500,
            "message" : "Internal server error",
        }),
    )

@app.get("/")
async def hello_world():
    return {"message": "Hello, this is fdsn module backend!"}


#executor main
if __name__ == "__main__":
    # uvicorn.run(app, host="127.0.0.1", port=9090)
    uvicorn.run('main:app', reload=True, port=9090)