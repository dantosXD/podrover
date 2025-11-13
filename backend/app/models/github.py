"""GitHub integration database models"""
from sqlalchemy import Column, String, Integer, ForeignKey, Text, DateTime, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from .base import BaseModel


class GitHubIntegration(BaseModel):
    """GitHub OAuth integration for a user"""
    __tablename__ = "github_integrations"

    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    # GitHub OAuth tokens
    access_token = Column(Text, nullable=False)
    refresh_token = Column(Text, nullable=True)
    expires_at = Column(DateTime, nullable=True)

    # GitHub user information
    github_user_id = Column(String(255), unique=True, nullable=False, index=True)
    github_username = Column(String(255), nullable=False)
    github_email = Column(String(255), nullable=True)
    avatar_url = Column(String(512), nullable=True)

    # Webhook configuration
    webhook_registered = Column(Boolean, default=False, nullable=False)
    webhook_id = Column(String(255), nullable=True)  # GitHub webhook ID
    webhook_secret = Column(Text, nullable=True)  # HMAC secret for webhook validation

    # Timestamps
    connected_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_used = Column(DateTime, nullable=True)

    # Relationships
    user = relationship("User", backref="github_integrations")

    def __repr__(self) -> str:
        return f"<GitHubIntegration(user_id={self.user_id}, github_username={self.github_username})>"
