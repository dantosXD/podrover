"""Authentication endpoints"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.database import get_db
from app.models import User
from app.schemas.user import UserCreate, UserLogin, TokenResponse, UserResponse
from app.security import hash_password, verify_password, create_access_token, decode_token
import structlog

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


async def get_current_user_from_token(
    user_id: int = Depends(lambda credentials: None),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Get current user from decoded token"""
    if not user_id:
        raise HTTPException(status_code=401, detail="Not authenticated")

    stmt = select(User).where(User.id == user_id)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or inactive")

    return user


@router.post("/register", response_model=TokenResponse)
async def register(user_data: UserCreate, db: AsyncSession = Depends(get_db)):
    """Register a new user"""
    # Check if user already exists
    stmt = select(User).where(User.email == user_data.email)
    result = await db.execute(stmt)
    existing_user = result.scalar_one_or_none()

    if existing_user:
        logger.warning("user_registration_failed", email=user_data.email, reason="email_exists")
        raise HTTPException(status_code=409, detail="Email already registered")

    # Check if username exists
    stmt = select(User).where(User.username == user_data.username)
    result = await db.execute(stmt)
    existing_user = result.scalar_one_or_none()

    if existing_user:
        logger.warning("user_registration_failed", username=user_data.username, reason="username_exists")
        raise HTTPException(status_code=409, detail="Username already taken")

    # Create new user
    hashed_password = hash_password(user_data.password)
    new_user = User(
        email=user_data.email,
        username=user_data.username,
        hashed_password=hashed_password,
        is_active=True,
        is_admin=False,
    )

    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)

    logger.info("user_registered", user_id=new_user.id, email=new_user.email)

    # Create access token
    access_token = create_access_token(new_user.id)

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        user=UserResponse.from_orm(new_user),
    )


@router.post("/login", response_model=TokenResponse)
async def login(credentials: UserLogin, db: AsyncSession = Depends(get_db)):
    """Login user and return access token"""
    # Find user by email
    stmt = select(User).where(User.email == credentials.email)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if not user:
        logger.warning("login_failed", email=credentials.email, reason="user_not_found")
        raise HTTPException(status_code=401, detail="Invalid credentials")

    # Verify password
    if not verify_password(credentials.password, user.hashed_password):
        logger.warning("login_failed", email=credentials.email, reason="invalid_password")
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not user.is_active:
        logger.warning("login_failed", email=credentials.email, reason="user_inactive")
        raise HTTPException(status_code=401, detail="User account is inactive")

    # Create access token
    access_token = create_access_token(user.id)

    logger.info("user_login", user_id=user.id, email=user.email)

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        user=UserResponse.from_orm(user),
    )
