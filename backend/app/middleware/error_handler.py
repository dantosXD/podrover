"""Global error handling and standardization"""
from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import IntegrityError
import structlog
from datetime import datetime

logger = structlog.get_logger(__name__)


async def custom_http_exception_handler(request: Request, exc):
    """Handle HTTPException with standardization"""
    from app.schemas.error import ErrorResponse, ErrorCode
    from fastapi import HTTPException

    error_code_map = {
        400: ErrorCode.VALIDATION_ERROR,
        401: ErrorCode.AUTHENTICATION_ERROR,
        403: ErrorCode.AUTHORIZATION_ERROR,
        404: ErrorCode.NOT_FOUND,
        409: ErrorCode.CONFLICT,
        500: ErrorCode.INTERNAL_ERROR,
    }

    error_code = error_code_map.get(exc.status_code, ErrorCode.INTERNAL_ERROR)

    response = ErrorResponse(
        error_code=error_code,
        message=exc.detail,
        timestamp=datetime.utcnow().isoformat(),
        path=str(request.url.path)
    )

    logger.warning(
        "http_exception",
        status_code=exc.status_code,
        path=str(request.url.path),
        detail=exc.detail
    )

    return JSONResponse(
        status_code=exc.status_code,
        content=response.dict(exclude_none=True)
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle validation errors"""
    from app.schemas.error import ErrorResponse, ErrorCode

    response = ErrorResponse(
        error_code=ErrorCode.VALIDATION_ERROR,
        message="Request validation failed",
        detail=str(exc),
        timestamp=datetime.utcnow().isoformat(),
        path=str(request.url.path)
    )

    logger.warning(
        "validation_error",
        path=str(request.url.path),
        errors=exc.errors()
    )

    return JSONResponse(
        status_code=422,
        content=response.dict(exclude_none=True)
    )


async def general_exception_handler(request: Request, exc: Exception):
    """Handle all unhandled exceptions"""
    from app.schemas.error import ErrorResponse, ErrorCode

    response = ErrorResponse(
        error_code=ErrorCode.INTERNAL_ERROR,
        message="An unexpected error occurred",
        timestamp=datetime.utcnow().isoformat(),
        path=str(request.url.path)
    )

    logger.error(
        "unhandled_exception",
        path=str(request.url.path),
        exc_info=True
    )

    return JSONResponse(
        status_code=500,
        content=response.dict(exclude_none=True)
    )


async def database_error_handler(request: Request, exc: IntegrityError):
    """Handle database integrity errors"""
    from app.schemas.error import ErrorResponse, ErrorCode

    # Check for unique constraint violation
    if "unique constraint" in str(exc).lower():
        error_code = ErrorCode.CONFLICT
        message = "Resource already exists"
        status_code = 409
    else:
        error_code = ErrorCode.DATABASE_ERROR
        message = "Database operation failed"
        status_code = 500

    response = ErrorResponse(
        error_code=error_code,
        message=message,
        timestamp=datetime.utcnow().isoformat(),
        path=str(request.url.path)
    )

    logger.error(
        "database_error",
        path=str(request.url.path),
        exc_info=True
    )

    return JSONResponse(
        status_code=status_code,
        content=response.dict(exclude_none=True)
    )
