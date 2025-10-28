import sys
from fastapi import APIRouter, FastAPI, HTTPException, Form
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

db_host = os.getenv("MONGODB_HOST", "mongodb")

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
    await app.userdata.connect("mongodb://user:pass@" + db_host + ":27017/", "tutorial_2fa")
    yield
    # Close the database connection
    await app.userdata.close()


@router.post("/register")
async def register_user(req: RegisterRequest):
    logger.info(f"Registering user: {req.username}")

    if await app.userdata.userExists(req.username):
        logger.error(f"User already exists: {req.username}")
        raise HTTPException(status_code=400, detail="User already exists")

    # Generate a secret for TOTP
    secret = pyotp.random_base32()
    logger.debug(f"Generated secret: {secret}")
    await app.userdata.createUser(req.username, secret)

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
async def verify_2fa(req: VerifyRequest):
    logger.info(f"Verifying 2FA for user: {req.username}")
    user = await app.userdata.findUser(req.username)
    if user is None:
        logger.error(f"User not found: {req.username}")
        raise HTTPException(status_code=404, detail="User not found")
    
    verified = (("verified" in user) and (user["verified"] > 0))

    totp = pyotp.TOTP(user["secret"])
    if totp.verify(req.token, valid_window=1):
        logger.info(f"2FA verification successful for user: {req.username}")

        if not verified:
            await app.userdata.setUserVerified(req.username)
        else:
            await app.userdata.logUserAuthentication(req.username)

        #reload user for debug purposes
        user = await app.userdata.findUser(req.username)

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
