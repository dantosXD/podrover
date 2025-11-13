"""WebSocket message types and schemas for real-time updates"""
from pydantic import BaseModel, Field
from typing import Optional, Any
from datetime import datetime
from enum import Enum


class MessageType(str, Enum):
    """WebSocket message types"""
    DEPLOYMENT_STATUS = "deployment_status"
    DEPLOYMENT_LOG = "deployment_log"
    BUILD_LOG = "build_log"
    CONTAINER_STATUS = "container_status"
    METRICS = "metrics"
    HEALTH_CHECK = "health_check"
    ERROR = "error"
    PING = "ping"
    PONG = "pong"


class DeploymentStatusMessage(BaseModel):
    """Deployment status update message"""
    type: MessageType = Field(default=MessageType.DEPLOYMENT_STATUS)
    app_id: int = Field(..., description="App ID")
    status: str = Field(..., description="Deployment status (queued, in_progress, completed, failed)")
    progress: int = Field(default=0, ge=0, le=100, description="Progress percentage")
    message: Optional[str] = Field(None, description="Status message")
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class DeploymentLogMessage(BaseModel):
    """Deployment log message"""
    type: MessageType = Field(default=MessageType.DEPLOYMENT_LOG)
    app_id: int = Field(..., description="App ID")
    level: str = Field(default="info", description="Log level (debug, info, warning, error)")
    message: str = Field(..., description="Log message")
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class BuildLogMessage(BaseModel):
    """Build log message"""
    type: MessageType = Field(default=MessageType.BUILD_LOG)
    job_id: str = Field(..., description="Build job ID")
    app_id: int = Field(..., description="App ID")
    level: str = Field(default="info", description="Log level")
    message: str = Field(..., description="Log message")
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ContainerStatusMessage(BaseModel):
    """Container status update message"""
    type: MessageType = Field(default=MessageType.CONTAINER_STATUS)
    app_id: int = Field(..., description="App ID")
    container_id: str = Field(..., description="Container ID")
    status: str = Field(..., description="Container status (created, running, stopped, exited)")
    exit_code: Optional[int] = Field(None, description="Container exit code if stopped")
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class MetricsMessage(BaseModel):
    """Metrics update message"""
    type: MessageType = Field(default=MessageType.METRICS)
    app_id: int = Field(..., description="App ID")
    cpu_usage: float = Field(..., ge=0, le=100, description="CPU usage percentage")
    memory_usage: int = Field(..., ge=0, description="Memory usage in MB")
    memory_total: int = Field(..., ge=0, description="Total available memory in MB")
    disk_usage: int = Field(..., ge=0, description="Disk usage in MB")
    disk_total: int = Field(..., ge=0, description="Total disk capacity in MB")
    network_in: int = Field(default=0, ge=0, description="Network bytes received")
    network_out: int = Field(default=0, ge=0, description="Network bytes sent")
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class HealthCheckMessage(BaseModel):
    """Health check result message"""
    type: MessageType = Field(default=MessageType.HEALTH_CHECK)
    app_id: int = Field(..., description="App ID")
    status: str = Field(..., description="Health check status (healthy, unhealthy, unknown)")
    response_time: Optional[float] = Field(None, ge=0, description="Response time in milliseconds")
    error: Optional[str] = Field(None, description="Error message if unhealthy")
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ErrorMessage(BaseModel):
    """Error message"""
    type: MessageType = Field(default=MessageType.ERROR)
    error_code: str = Field(..., description="Error code identifier")
    message: str = Field(..., description="Error message")
    details: Optional[dict] = Field(None, description="Additional error details")
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class PingMessage(BaseModel):
    """Ping message for connection keep-alive"""
    type: MessageType = Field(default=MessageType.PING)
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class PongMessage(BaseModel):
    """Pong message for connection keep-alive"""
    type: MessageType = Field(default=MessageType.PONG)
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# Union type for all possible WebSocket messages
WebSocketMessage = (
    DeploymentStatusMessage |
    DeploymentLogMessage |
    BuildLogMessage |
    ContainerStatusMessage |
    MetricsMessage |
    HealthCheckMessage |
    ErrorMessage |
    PingMessage |
    PongMessage
)
