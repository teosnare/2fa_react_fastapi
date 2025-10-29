import sys
from fastapi import APIRouter, FastAPI, HTTPException, Form, Cookie, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import pyotp
import qrcode
import io
from loguru import logger
import json
import os
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from src.user_data import UserData

logger.remove()
logger.add(sys.stderr, level="INFO") 
logger.info("Starting FastAPI application")

MONGODB_HOST = os.getenv("MONGODB_HOST", "mongodb")
SESSION_EXPIRE_SECONDS = int(os.getenv("SESSION_EXPIRE_SECONDS", 3600))  # 1 ora
SESSION_COOKIE_NAME = os.getenv("SESSION_COOKIE_NAME", "session_id")


class RegisterRequest(BaseModel):
    username: str

class VerifyRequest(BaseModel):
    username: str
    token: str
    
router = APIRouter(
    prefix="/api",
)


# define a lifespan method for fastapi
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Start the database connection
    app.userdata = UserData()
    await app.userdata.connect("mongodb://user:pass@" + MONGODB_HOST + ":27017/", "tutorial_2fa")
    yield
    # Close the database connection
    await app.userdata.close()


@router.post("/register")
async def register_user(req: RegisterRequest):
    logger.info(f"Registering user: {req.username}")

    if await app.userdata.user_exists(req.username):
        logger.error(f"User already exists: {req.username}")
        raise HTTPException(status_code=400, detail="User already exists")

    # Generate a secret for TOTP
    secret = pyotp.random_base32()
    logger.debug(f"Generated secret: {secret}")
    await app.userdata.create_user(req.username, secret)

    # Create provisioning URI
    uri = pyotp.totp.TOTP(secret).provisioning_uri(name=req.username, issuer_name="MyFastAPIApp")
    logger.debug(f"Provisioning URI: {uri}")

    # Generate QR code as image in memory
    img = qrcode.make(uri)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
 
    return StreamingResponse(buf, media_type="image/png")

@router.post("/verify")
async def verify_2fa(req: VerifyRequest, response: Response):
    logger.info(f"Verifying 2FA for user: {req.username}")
    user = await app.userdata.find_user(req.username)
    if user is None:
        logger.error(f"User not found: {req.username}")
        raise HTTPException(status_code=404, detail="User not found")
    
    verified = (("verified" in user) and (user["verified"] > 0))

    totp = pyotp.TOTP(user["secret"])
    if totp.verify(req.token, valid_window=1):
        logger.info(f"2FA verification successful for user: {req.username}")

        if not verified:
            await app.userdata.set_user_verified(req.username)
        else:
            await app.userdata.log_user_authentication(req.username)

        #reload user for debug purposes
        user = await app.userdata.find_user(req.username)

        session = await app.userdata.create_session(user["_id"], SESSION_EXPIRE_SECONDS)

        response.set_cookie(
            key=SESSION_COOKIE_NAME,
            value=session["session_id"],
            httponly=True,
            samesite="lax",
            max_age=SESSION_EXPIRE_SECONDS,
        )

        logger.info(f"User verified: {user}")
        return {"success": True, "message": "✅ 2FA verification successful"}
    else:
        logger.error(f"Invalid 2FA code for user: {req.username}")
        raise HTTPException(status_code=401, detail="❌ Invalid 2FA code")


app: FastAPI = FastAPI(lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)
