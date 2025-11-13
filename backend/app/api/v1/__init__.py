"""API V1 Routes Package"""
from fastapi import APIRouter
from app.api.v1.auth import router as auth_router
from app.api.v1.apps import router as apps_router
from app.api.v1.github import router as github_router
from app.api.v1.websocket import router as websocket_router

api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(apps_router)
api_router.include_router(github_router)
api_router.include_router(websocket_router)

__all__ = ["api_router"]
