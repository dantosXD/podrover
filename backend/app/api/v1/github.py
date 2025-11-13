"""GitHub OAuth integration API endpoints"""
import secrets
import httpx
import json
from fastapi import APIRouter, Depends, HTTPException, Query, Header, Request, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.security import get_current_user
from app.models import User
from app.schemas.github import (
    GitHubOAuthCallback,
    GitHubIntegrationResponse,
    GitHubRepo,
)
from app.services.github import GitHubOAuthService, GitHubIntegrationService, GitHubWebhookService
from app.models import GitHubIntegration
import structlog
from pydantic import BaseModel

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


class WebhookRegistrationRequest(BaseModel):
    """Request to register a webhook"""
    owner: str = Query(..., description="Repository owner")
    repo: str = Query(..., description="Repository name")
    webhook_url: str = Query(..., description="Webhook URL where GitHub will send events")
    events: list[str] = Query(default=["push"], description="GitHub events to subscribe to")


@router.post("/webhooks/{owner}/{repo}/register")
async def register_webhook(
    owner: str,
    repo: str,
    webhook_url: str,
    events: list[str] = Query(default=["push"]),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """Register a webhook for a GitHub repository

    Args:
        owner: Repository owner
        repo: Repository name
        webhook_url: URL where GitHub will send webhook events
        events: List of GitHub events to subscribe to
        db: Database session
        current_user: Authenticated user

    Returns:
        Webhook configuration details
    """
    integration = await GitHubIntegrationService.get_integration(db, current_user.id)
    if not integration:
        raise HTTPException(
            status_code=404,
            detail="GitHub integration not found. Please connect GitHub first.",
        )

    # Generate webhook secret
    webhook_secret = GitHubOAuthService.generate_webhook_secret()

    # Register webhook with GitHub
    webhook_info = await GitHubWebhookService.register_webhook(
        integration.access_token,
        owner,
        repo,
        webhook_url,
        webhook_secret,
        events,
    )

    if not webhook_info:
        logger.error(
            "webhook_registration_failed",
            user_id=current_user.id,
            repo=f"{owner}/{repo}",
        )
        raise HTTPException(
            status_code=500,
            detail="Failed to register webhook with GitHub",
        )

    # Update integration with webhook info
    integration.webhook_registered = True
    integration.webhook_id = str(webhook_info.get("id"))
    integration.webhook_secret = webhook_secret
    await db.commit()

    logger.info(
        "webhook_registered_successfully",
        user_id=current_user.id,
        repo=f"{owner}/{repo}",
        webhook_id=webhook_info.get("id"),
    )

    return {
        "webhook_id": webhook_info.get("id"),
        "url": webhook_info.get("url"),
        "active": webhook_info.get("active"),
        "secret": webhook_secret,
    }


@router.delete("/webhooks/{owner}/{repo}/unregister")
async def unregister_webhook(
    owner: str,
    repo: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """Unregister a webhook from a GitHub repository

    Args:
        owner: Repository owner
        repo: Repository name
        db: Database session
        current_user: Authenticated user

    Returns:
        Success message
    """
    integration = await GitHubIntegrationService.get_integration(db, current_user.id)
    if not integration:
        raise HTTPException(
            status_code=404,
            detail="GitHub integration not found",
        )

    if not integration.webhook_id:
        raise HTTPException(
            status_code=404,
            detail="No webhook registered for this repository",
        )

    # Unregister webhook from GitHub
    success = await GitHubWebhookService.unregister_webhook(
        integration.access_token,
        owner,
        repo,
        int(integration.webhook_id),
    )

    if not success:
        raise HTTPException(
            status_code=500,
            detail="Failed to unregister webhook from GitHub",
        )

    # Clear webhook info from integration
    integration.webhook_registered = False
    integration.webhook_id = None
    integration.webhook_secret = None
    await db.commit()

    logger.info(
        "webhook_unregistered_successfully",
        user_id=current_user.id,
        repo=f"{owner}/{repo}",
    )

    return {"message": "Webhook unregistered successfully"}


@router.get("/webhooks/{owner}/{repo}/list")
async def list_webhooks(
    owner: str,
    repo: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[dict]:
    """List all webhooks for a GitHub repository

    Args:
        owner: Repository owner
        repo: Repository name
        db: Database session
        current_user: Authenticated user

    Returns:
        List of webhook configurations
    """
    integration = await GitHubIntegrationService.get_integration(db, current_user.id)
    if not integration:
        raise HTTPException(
            status_code=404,
            detail="GitHub integration not found. Please connect GitHub first.",
        )

    webhooks = await GitHubWebhookService.get_webhooks(
        integration.access_token,
        owner,
        repo,
    )

    if webhooks is None:
        raise HTTPException(
            status_code=500,
            detail="Failed to fetch webhooks from GitHub",
        )

    logger.info(
        "webhooks_listed",
        user_id=current_user.id,
        repo=f"{owner}/{repo}",
        webhook_count=len(webhooks),
    )

    return webhooks


@router.post("/webhooks/push")
async def github_webhook_receiver(
    request: Request,
    x_github_event: str = Header(None),
    x_hub_signature_256: str = Header(None),
    db: AsyncSession = Depends(get_db),
    background_tasks: BackgroundTasks = BackgroundTasks(),
) -> dict:
    """Receive and process GitHub webhook events

    This endpoint receives push events from GitHub and validates the signature.
    Valid push events are processed asynchronously via background tasks.

    Args:
        request: FastAPI request object
        x_github_event: GitHub event type header
        x_hub_signature_256: GitHub webhook signature
        db: Database session
        background_tasks: Background task manager

    Returns:
        Acknowledgment response (200 OK immediately, processing happens async)
    """
    # Validate required headers
    if not x_github_event:
        logger.error("webhook_missing_event_header")
        raise HTTPException(
            status_code=400,
            detail="Missing X-GitHub-Event header",
        )

    if not x_hub_signature_256:
        logger.error("webhook_missing_signature_header")
        raise HTTPException(
            status_code=400,
            detail="Missing X-Hub-Signature-256 header",
        )

    # Get request body
    try:
        body = await request.body()
        payload = json.loads(body)
    except json.JSONDecodeError:
        logger.error("webhook_invalid_json")
        raise HTTPException(
            status_code=400,
            detail="Invalid JSON in request body",
        )

    # Only process push events
    if x_github_event != "push":
        logger.info("webhook_event_ignored", event_type=x_github_event)
        return {"message": "Event type not processed"}

    # Extract repository info from payload
    repo_full_name = payload.get("repository", {}).get("full_name")
    if not repo_full_name:
        logger.error("webhook_missing_repo_info")
        raise HTTPException(
            status_code=400,
            detail="Missing repository information in payload",
        )

    # Find GitHub integration by repository
    owner, repo = repo_full_name.split("/", 1)

    # Verify webhook signature
    webhook_secret = None
    try:
        # Try to find the integration to get the webhook secret
        from sqlalchemy.future import select
        stmt = select(GitHubIntegration).where(
            (GitHubIntegration.github_username == owner)
            | (GitHubIntegration.webhook_id.isnot(None))
        )
        result = await db.execute(stmt)
        integration = result.scalar_one_or_none()

        if integration and integration.webhook_secret:
            webhook_secret = integration.webhook_secret

            # Verify signature
            is_valid = GitHubOAuthService.verify_webhook_signature(
                body,
                x_hub_signature_256,
                webhook_secret,
            )

            if not is_valid:
                logger.warning(
                    "webhook_signature_invalid",
                    repo=repo_full_name,
                )
                raise HTTPException(
                    status_code=401,
                    detail="Invalid webhook signature",
                )
    except Exception as e:
        if isinstance(e, HTTPException):
            raise
        logger.error("webhook_signature_verification_error", error=str(e))
        raise HTTPException(
            status_code=500,
            detail="Error verifying webhook signature",
        )

    # Log successful webhook reception
    branch = payload.get("ref", "").split("/")[-1]
    commit_count = len(payload.get("commits", []))
    logger.info(
        "webhook_received_valid",
        repo=repo_full_name,
        branch=branch,
        commits=commit_count,
    )

    # Process webhook asynchronously
    background_tasks.add_task(
        process_webhook_push,
        payload=payload,
        repo_full_name=repo_full_name,
        db=db,
    )

    # Return 200 OK immediately
    return {
        "message": "Webhook received and queued for processing",
        "repository": repo_full_name,
        "branch": branch,
    }


async def process_webhook_push(
    payload: dict,
    repo_full_name: str,
    db: AsyncSession,
) -> None:
    """Process GitHub push webhook asynchronously

    Args:
        payload: GitHub webhook payload
        repo_full_name: Repository full name (owner/repo)
        db: Database session
    """
    try:
        # Extract information from payload
        branch = payload.get("ref", "").split("/")[-1]
        after = payload.get("after")
        commits = payload.get("commits", [])
        repo_info = payload.get("repository", {})
        git_url = repo_info.get("clone_url") or repo_info.get("ssh_url")

        logger.info(
            "webhook_processing_started",
            repo=repo_full_name,
            branch=branch,
            commit_sha=after,
            commit_count=len(commits),
        )

        # Trigger deployment pipeline
        from app.services.deployment import DeploymentPipeline
        deployment_result = await DeploymentPipeline.trigger_deployment_from_webhook(
            db=db,
            repo_full_name=repo_full_name,
            git_url=git_url,
            branch=branch,
            commit_sha=after,
        )

        if deployment_result:
            logger.info(
                "webhook_deployment_triggered",
                repo=repo_full_name,
                branch=branch,
                app_id=deployment_result.get("app_id"),
                build_job_id=deployment_result.get("build_job_id"),
            )
        else:
            logger.info(
                "webhook_processing_no_deployment",
                repo=repo_full_name,
                branch=branch,
                reason="No associated app found",
            )

        logger.info(
            "webhook_processing_completed",
            repo=repo_full_name,
            branch=branch,
        )

    except Exception as e:
        logger.error(
            "webhook_processing_error",
            repo=repo_full_name,
            error=str(e),
        )
