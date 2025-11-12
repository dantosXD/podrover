"""Build Model for Git-based deployments"""
from sqlalchemy import Column, String, Integer, ForeignKey, Text, Enum
from sqlalchemy.orm import relationship
from enum import Enum as PyEnum
from .base import BaseModel


class BuildStatus(str, PyEnum):
    """Build status"""
    QUEUED = "queued"
    BUILDING = "building"
    COMPLETED = "completed"
    FAILED = "failed"


class Build(BaseModel):
    """Build record for app deployments"""
    __tablename__ = "builds"

    app_id = Column(Integer, ForeignKey("apps.id"), nullable=False)
    commit_sha = Column(String(255), nullable=True)
    git_branch = Column(String(255), nullable=True)
    status = Column(Enum(BuildStatus), default=BuildStatus.QUEUED, nullable=False)
    logs = Column(Text, nullable=True)
    error_message = Column(Text, nullable=True)

    # Relationships
    app = relationship("App", back_populates="builds")

    def __repr__(self) -> str:
        return f"<Build {self.id} for app {self.app_id}>"
