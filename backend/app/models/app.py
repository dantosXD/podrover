"""Application Model"""
from sqlalchemy import Column, String, Integer, ForeignKey, Text, Enum, DateTime, JSON
from sqlalchemy.orm import relationship
from enum import Enum as PyEnum
from datetime import datetime
from .base import BaseModel


class AppStatus(str, PyEnum):
    """App deployment status"""
    PENDING = "pending"
    RUNNING = "running"
    STOPPED = "stopped"
    FAILED = "failed"
    REMOVED = "removed"


class App(BaseModel):
    """Deployed application model"""
    __tablename__ = "apps"

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(255), nullable=False)
    domain = Column(String(255), unique=True, nullable=True)
    container_id = Column(String(255), nullable=True)
    status = Column(Enum(AppStatus), default=AppStatus.PENDING, nullable=False)
    description = Column(Text, nullable=True)

    # Git deployment fields
    git_repository = Column(String(512), nullable=True)  # GitHub repo full name or URL
    git_branch = Column(String(255), default="main", nullable=True)
    last_commit = Column(String(255), nullable=True)  # Last deployed commit SHA
    last_deployed = Column(DateTime, nullable=True)

    # Container configuration
    port = Column(Integer, default=3000, nullable=False)
    environment = Column(JSON, default={}, nullable=False)  # Environment variables

    # Relationships
    user = relationship("User", back_populates="apps")
    builds = relationship("Build", back_populates="app", cascade="all, delete-orphan")
    deployments = relationship("Deployment", back_populates="app", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<App {self.name}>"
