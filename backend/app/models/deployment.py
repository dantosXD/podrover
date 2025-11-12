"""Deployment Model"""
from sqlalchemy import Column, Integer, ForeignKey, Text, Enum
from sqlalchemy.orm import relationship
from enum import Enum as PyEnum
from .base import BaseModel


class DeploymentStatus(str, PyEnum):
    """Deployment status"""
    PENDING = "pending"
    DEPLOYING = "deploying"
    RUNNING = "running"
    FAILED = "failed"
    STOPPED = "stopped"


class Deployment(BaseModel):
    """Deployment record"""
    __tablename__ = "deployments"

    app_id = Column(Integer, ForeignKey("apps.id"), nullable=False)
    build_id = Column(Integer, ForeignKey("builds.id"), nullable=True)
    status = Column(Enum(DeploymentStatus), default=DeploymentStatus.PENDING, nullable=False)
    logs = Column(Text, nullable=True)
    error_message = Column(Text, nullable=True)

    # Relationships
    app = relationship("App", back_populates="deployments")

    def __repr__(self) -> str:
        return f"<Deployment {self.id} for app {self.app_id}>"
