"""Security utilities for password hashing and JWT tokens"""
from datetime import datetime, timedelta
from typing import Optional
import jwt
from bcrypt import hashpw, gensalt, checkpw
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.config import settings
import structlog

logger = structlog.get_logger(__name__)

# HTTP Bearer scheme for JWT authentication
security = HTTPBearer()


def hash_password(password: str) -> str:
    """Hash a password using bcrypt (synchronous)"""
    return hashpw(password.encode('utf-8'), gensalt()).decode('utf-8')


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    return checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))


def create_access_token(user_id: int, expires_delta: Optional[timedelta] = None) -> str:
    """Create a JWT access token"""
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(
            minutes=settings.access_token_expire_minutes
        )

    to_encode = {
        "sub": str(user_id),
        "exp": expire,
        "iat": datetime.utcnow(),
    }

    encoded_jwt = jwt.encode(
        to_encode,
        settings.secret_key,
        algorithm=settings.algorithm,
    )

    logger.debug("access_token_created", user_id=user_id, expires_at=expire.isoformat())
    return encoded_jwt


def decode_token(token: str) -> Optional[int]:
    """Decode and validate a JWT token, returns user_id"""
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm],
        )
        user_id: str = payload.get("sub")
        if user_id is None:
            logger.warning("token_decode_error", reason="missing_sub_claim")
            return None
        return int(user_id)
    except jwt.ExpiredSignatureError:
        logger.warning("token_decode_error", reason="expired")
        return None
    except jwt.InvalidTokenError as e:
        logger.warning("token_decode_error", reason=str(e))
        return None


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """Dependency to get current authenticated user from JWT token"""
    from app.models import User
    from app.database import get_db
    from sqlalchemy.future import select

    token = credentials.credentials
    user_id = decode_token(token)

    if not user_id:
        logger.warning("auth_token_invalid")
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    # This will be injected by FastAPI
    # We need to handle this differently in endpoints
    return user_id
