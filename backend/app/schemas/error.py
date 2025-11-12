"""Error response schemas for standardized error handling"""
from pydantic import BaseModel
from typing import Optional, Any
from enum import Enum


class ErrorCode(str, Enum):
    """Standard error codes"""
    VALIDATION_ERROR = "VALIDATION_ERROR"
    AUTHENTICATION_ERROR = "AUTHENTICATION_ERROR"
    AUTHORIZATION_ERROR = "AUTHORIZATION_ERROR"
    NOT_FOUND = "NOT_FOUND"
    CONFLICT = "CONFLICT"
    INTERNAL_ERROR = "INTERNAL_ERROR"
    DATABASE_ERROR = "DATABASE_ERROR"
    EXTERNAL_SERVICE_ERROR = "EXTERNAL_SERVICE_ERROR"


class ErrorResponse(BaseModel):
    """Standardized error response"""
    error_code: ErrorCode
    message: str
    detail: Optional[str] = None
    timestamp: Optional[str] = None
    path: Optional[str] = None

    class Config:
        from_attributes = True
