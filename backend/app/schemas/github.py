"""GitHub OAuth and integration schemas"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class GitHubCredentials(BaseModel):
    """GitHub OAuth credentials"""
    access_token: str = Field(..., description="GitHub OAuth access token")
    refresh_token: Optional[str] = Field(None, description="GitHub OAuth refresh token")
    token_type: str = Field(default="bearer", description="Token type (usually 'bearer')")
    expires_at: Optional[int] = Field(None, description="Token expiration timestamp")


class GitHubUser(BaseModel):
    """GitHub user information from OAuth"""
    id: int = Field(..., description="GitHub user ID")
    login: str = Field(..., description="GitHub username")
    email: Optional[str] = Field(None, description="GitHub user email")
    avatar_url: Optional[str] = Field(None, description="GitHub avatar URL")
    bio: Optional[str] = Field(None, description="GitHub user bio")
    location: Optional[str] = Field(None, description="GitHub user location")
    public_repos: int = Field(default=0, description="Number of public repositories")


class GitHubRepo(BaseModel):
    """GitHub repository information"""
    id: int = Field(..., description="GitHub repository ID")
    name: str = Field(..., description="Repository name")
    full_name: str = Field(..., description="Repository full name (owner/repo)")
    url: str = Field(..., description="Repository URL")
    private: bool = Field(..., description="Whether repository is private")
    description: Optional[str] = Field(None, description="Repository description")
    language: Optional[str] = Field(None, description="Primary programming language")
    default_branch: str = Field(default="main", description="Default branch name")
    html_url: str = Field(..., description="GitHub HTML URL")


class GitHubIntegrationResponse(BaseModel):
    """GitHub integration details for user"""
    id: int
    user_id: int
    github_user_id: str
    github_username: str
    github_email: Optional[str]
    avatar_url: Optional[str]
    connected_at: datetime

    class Config:
        from_attributes = True


class GitHubWebhookPayload(BaseModel):
    """GitHub webhook payload for push events"""
    ref: str = Field(..., description="Git reference (e.g., refs/heads/main)")
    repository: dict = Field(..., description="Repository information")
    pusher: dict = Field(..., description="Pusher information")
    commits: list = Field(default=[], description="Commit list")


class GitHubOAuthCallback(BaseModel):
    """GitHub OAuth callback parameters"""
    code: str = Field(..., description="Authorization code from GitHub")
    state: str = Field(..., description="State parameter for CSRF protection")


class GitHubWebhookPush(BaseModel):
    """GitHub push event webhook payload"""
    ref: str = Field(..., description="Git reference (e.g., refs/heads/main)")
    before: str = Field(..., description="Previous commit SHA")
    after: str = Field(..., description="New commit SHA")
    repository: dict = Field(..., description="Repository information")
    pusher: dict = Field(..., description="Pusher information")
    commits: list[dict] = Field(default=[], description="List of commits")


class WebhookValidationResponse(BaseModel):
    """Response from webhook validation"""
    valid: bool = Field(..., description="Whether webhook signature is valid")
    error: Optional[str] = Field(None, description="Error message if invalid")
