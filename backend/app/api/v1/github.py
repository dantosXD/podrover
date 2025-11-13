"""GitHub OAuth integration API endpoints"""
import secrets
import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.security import get_current_user
from app.models import User
from app.schemas.github import (
    GitHubOAuthCallback,
    GitHubIntegrationResponse,
    GitHubRepo,
)
from app.services.github import GitHubOAuthService, GitHubIntegrationService
from app.models import GitHubIntegration
import structlog

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/github", tags=["github"])


@router.get("/auth/url")
async def get_github_auth_url(
    current_user: User = Depends(get_current_user),
) -> dict:
    """Get GitHub OAuth authorization URL

    Returns:
        Dict with authorization_url and state token
    """
    state = secrets.token_urlsafe(32)
    auth_url = GitHubOAuthService.get_authorization_url(state)

    logger.info("github_auth_url_requested", user_id=current_user.id)

    return {
        "authorization_url": auth_url,
        "state": state,
    }


@router.post("/auth/callback")
async def github_auth_callback(
    callback: GitHubOAuthCallback,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> GitHubIntegrationResponse:
    """Handle GitHub OAuth callback and create integration

    Args:
        callback: OAuth callback with code and state
        db: Database session
        current_user: Authenticated user

    Returns:
        GitHubIntegrationResponse with integration details
    """
    # Exchange code for token
    credentials = await GitHubOAuthService.exchange_code_for_token(callback.code)
    if not credentials:
        logger.error("github_token_exchange_failed", user_id=current_user.id)
        raise HTTPException(
            status_code=400,
            detail="Failed to exchange code for token",
        )

    # Fetch user info
    user_info = await GitHubOAuthService.get_user_info(credentials.access_token)
    if not user_info:
        logger.error("github_user_info_fetch_failed", user_id=current_user.id)
        raise HTTPException(
            status_code=400,
            detail="Failed to fetch GitHub user information",
        )

    # Create or update integration
    integration = await GitHubIntegrationService.create_integration(
        db,
        current_user.id,
        credentials,
        user_info,
    )

    logger.info(
        "github_integration_completed",
        user_id=current_user.id,
        github_user_id=user_info.id,
    )

    return GitHubIntegrationResponse.from_orm(integration)


@router.get("/integration")
async def get_github_integration(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> GitHubIntegrationResponse:
    """Get current user's GitHub integration

    Returns:
        GitHubIntegrationResponse with integration details
    """
    integration = await GitHubIntegrationService.get_integration(db, current_user.id)
    if not integration:
        raise HTTPException(
            status_code=404,
            detail="GitHub integration not found",
        )

    logger.info("github_integration_retrieved", user_id=current_user.id)
    return GitHubIntegrationResponse.from_orm(integration)


@router.delete("/integration")
async def delete_github_integration(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """Delete current user's GitHub integration

    Returns:
        Success message
    """
    success = await GitHubIntegrationService.delete_integration(db, current_user.id)
    if not success:
        raise HTTPException(
            status_code=404,
            detail="GitHub integration not found",
        )

    logger.info("github_integration_deleted_via_api", user_id=current_user.id)
    return {"message": "GitHub integration deleted"}


@router.get("/repositories")
async def list_github_repositories(
    page: int = Query(1, ge=1),
    per_page: int = Query(100, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[GitHubRepo]:
    """List user's GitHub repositories

    Args:
        page: Pagination page number
        per_page: Results per page (max 100)
        db: Database session
        current_user: Authenticated user

    Returns:
        List of GitHubRepo
    """
    integration = await GitHubIntegrationService.get_integration(db, current_user.id)
    if not integration:
        raise HTTPException(
            status_code=404,
            detail="GitHub integration not found. Please connect GitHub first.",
        )

    repos = await GitHubOAuthService.get_user_repos(
        integration.access_token,
        page=page,
        per_page=per_page,
    )
    if repos is None:
        logger.error(
            "github_repos_fetch_failed",
            user_id=current_user.id,
            github_user_id=integration.github_user_id,
        )
        raise HTTPException(
            status_code=500,
            detail="Failed to fetch repositories from GitHub",
        )

    logger.info(
        "github_repositories_listed",
        user_id=current_user.id,
        repo_count=len(repos),
    )
    return repos


@router.get("/repository/{owner}/{repo}")
async def get_github_repository(
    owner: str,
    repo: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> GitHubRepo:
    """Get details for a specific GitHub repository

    Args:
        owner: Repository owner
        repo: Repository name
        db: Database session
        current_user: Authenticated user

    Returns:
        GitHubRepo with repository details
    """
    integration = await GitHubIntegrationService.get_integration(db, current_user.id)
    if not integration:
        raise HTTPException(
            status_code=404,
            detail="GitHub integration not found. Please connect GitHub first.",
        )

    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(
                f"https://api.github.com/repos/{owner}/{repo}",
                headers={
                    "Authorization": f"Bearer {integration.access_token}",
                    "Accept": "application/vnd.github.v3+json",
                },
                timeout=10,
            )
            response.raise_for_status()
            data = response.json()

            repo_info = GitHubRepo(
                id=data.get("id"),
                name=data.get("name"),
                full_name=data.get("full_name"),
                url=data.get("clone_url", data.get("html_url")),
                private=data.get("private", False),
                description=data.get("description"),
                language=data.get("language"),
                default_branch=data.get("default_branch", "main"),
                html_url=data.get("html_url"),
            )

            logger.info(
                "github_repository_retrieved",
                user_id=current_user.id,
                repo=f"{owner}/{repo}",
            )
            return repo_info

        except Exception as e:
            logger.error(
                "github_repository_fetch_failed",
                user_id=current_user.id,
                repo=f"{owner}/{repo}",
                error=str(e),
            )
            raise HTTPException(
                status_code=500,
                detail=f"Failed to fetch repository {owner}/{repo}",
            )
