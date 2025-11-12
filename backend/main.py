"""PodRover FastAPI Application"""
import logging
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import IntegrityError
import structlog

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown"""
    logger.info("app_startup", service="podrover-api")
    yield
    logger.info("app_shutdown", service="podrover-api")


# Create FastAPI instance
app = FastAPI(
    title="PodRover API",
    description="Self-hosted PaaS platform for one-click app deployment",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS middleware - use environment variable for origins
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:8000").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
from app.api.v1 import api_router
app.include_router(api_router)


# Health check endpoint
@app.get("/health")
async def health_check() -> dict:
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "podrover-api",
        "version": "0.1.0"
    }


@app.get("/")
async def root() -> dict:
    """Root endpoint"""
    return {
        "message": "PodRover API",
        "docs": "/docs"
    }


# Register error handlers
from app.middleware.error_handler import (
    custom_http_exception_handler,
    validation_exception_handler,
    general_exception_handler as general_exception_handler_middleware,
    database_error_handler
)

app.add_exception_handler(HTTPException, custom_http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(IntegrityError, database_error_handler)
app.add_exception_handler(Exception, general_exception_handler_middleware)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
