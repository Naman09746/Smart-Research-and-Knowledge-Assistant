# app/routers/auth.py
from fastapi import APIRouter, HTTPException, status, Depends
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from app.models.schemas import TokenResponse, UserCredentials
from app.config import settings
from datetime import datetime, timedelta
from typing import Dict, Any
import jwt
import logging

logger = logging.getLogger(__name__)
router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")


def _create_access_token(subject: str, expires_minutes: int = 60) -> str:
    payload: Dict[str, Any] = {
        "sub": subject,
        "iat": datetime.utcnow(),
        "exp": datetime.utcnow() + timedelta(minutes=expires_minutes),
    }
    token = jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")
    return token


def verify_token(token: str) -> Dict[str, Any]:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        return payload
    except jwt.ExpiredSignatureError:
        logger.warning("Token expired")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except jwt.InvalidTokenError:
        logger.warning("Invalid token")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")


@router.post("/token", response_model=TokenResponse, tags=["Auth"])
async def token(form_data: OAuth2PasswordRequestForm = Depends()):
    """
    Token endpoint (OAuth2 password flow). NOTE: This implementation does not perform
    a real user lookup — replace with DB-backed auth in production.
    For demonstration / development, any username with password 'password' will succeed.
    """
    username = form_data.username
    password = form_data.password

    # === Replace this with DB lookup & secure password hashing (bcrypt/argon2) ===
    if password != "password":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    access_token = _create_access_token(subject=username, expires_minutes=60)
    logger.info("Issued token for user=%s", username)
    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/me", tags=["Auth"])
async def me(token: str = Depends(oauth2_scheme)):
    """
    Simple token introspection. In production you would fetch the user from the DB.
    """
    payload = verify_token(token)
    return {"username": payload.get("sub"), "expires": payload.get("exp")}
