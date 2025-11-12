"""Application management endpoints"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import desc
from app.database import get_db
from app.models import User, App, AppStatus
from app.schemas.user import UserResponse
from typing import List, Optional
from datetime import datetime
import structlog

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/api/v1/apps", tags=["apps"])


class AppCreate(BaseModel):
    """App creation schema"""
    name: str
    domain: Optional[str] = None
    description: Optional[str] = None


class AppResponse(BaseModel):
    """App response schema"""
    id: int
    user_id: int
    name: str
    domain: Optional[str]
    container_id: Optional[str]
    status: str
    description: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


async def get_current_user(db: AsyncSession = Depends(get_db)) -> User:
    """Get current user (placeholder - should be from token)"""
    # This is a simplified version - in production, extract from JWT token
    stmt = select(User).limit(1)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user


@router.get("", response_model=List[AppResponse])
async def list_apps(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all apps for current user"""
    stmt = (
        select(App)
        .where(App.user_id == current_user.id)
        .order_by(desc(App.created_at))
    )
    result = await db.execute(stmt)
    apps = result.scalars().all()

    logger.info("apps_listed", user_id=current_user.id, count=len(apps))
    return apps


@router.post("", response_model=AppResponse)
async def create_app(
    app_data: dict,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new app"""
    # Check if app name already exists for this user
    stmt = select(App).where(
        (App.user_id == current_user.id) & (App.name == app_data.get("name"))
    )
    result = await db.execute(stmt)
    existing_app = result.scalar_one_or_none()

    if existing_app:
        logger.warning("app_creation_failed", user_id=current_user.id, reason="app_name_exists")
        raise HTTPException(status_code=409, detail="App name already exists")

    # Create new app
    new_app = App(
        user_id=current_user.id,
        name=app_data.get("name"),
        domain=app_data.get("domain"),
        description=app_data.get("description"),
        status=AppStatus.PENDING,
    )

    db.add(new_app)
    await db.commit()
    await db.refresh(new_app)

    logger.info("app_created", user_id=current_user.id, app_id=new_app.id, name=new_app.name)
    return new_app


@router.get("/{app_id}", response_model=AppResponse)
async def get_app(
    app_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get app details"""
    stmt = select(App).where(
        (App.id == app_id) & (App.user_id == current_user.id)
    )
    result = await db.execute(stmt)
    app = result.scalar_one_or_none()

    if not app:
        logger.warning("app_not_found", user_id=current_user.id, app_id=app_id)
        raise HTTPException(status_code=404, detail="App not found")

    return app


@router.put("/{app_id}", response_model=AppResponse)
async def update_app(
    app_id: int,
    app_data: dict,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update app details"""
    stmt = select(App).where(
        (App.id == app_id) & (App.user_id == current_user.id)
    )
    result = await db.execute(stmt)
    app = result.scalar_one_or_none()

    if not app:
        logger.warning("app_not_found", user_id=current_user.id, app_id=app_id)
        raise HTTPException(status_code=404, detail="App not found")

    # Update fields
    if "name" in app_data:
        app.name = app_data["name"]
    if "domain" in app_data:
        app.domain = app_data["domain"]
    if "description" in app_data:
        app.description = app_data["description"]

    await db.commit()
    await db.refresh(app)

    logger.info("app_updated", user_id=current_user.id, app_id=app.id)
    return app


@router.delete("/{app_id}")
async def delete_app(
    app_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete an app"""
    stmt = select(App).where(
        (App.id == app_id) & (App.user_id == current_user.id)
    )
    result = await db.execute(stmt)
    app = result.scalar_one_or_none()

    if not app:
        logger.warning("app_not_found", user_id=current_user.id, app_id=app_id)
        raise HTTPException(status_code=404, detail="App not found")

    await db.delete(app)
    await db.commit()

    logger.info("app_deleted", user_id=current_user.id, app_id=app_id)
    return {"message": "App deleted successfully"}
