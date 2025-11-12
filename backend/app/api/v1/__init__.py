"""API V1 Routes Package"""
from fastapi import APIRouter
from app.api.v1.auth import router as auth_router
from app.api.v1.apps import router as apps_router

api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(apps_router)

__all__ = ["api_router"]
