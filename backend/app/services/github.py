"""GitHub OAuth integration service"""
import httpx
import hmac
import hashlib
from typing import Optional, Tuple
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.config import settings
from app.models import GitHubIntegration, User
from app.schemas.github import GitHubUser, GitHubRepo, GitHubCredentials
import structlog

logger = structlog.get_logger(__name__)

GITHUB_API_URL = "https://api.github.com"
GITHUB_OAUTH_URL = "https://github.com/login/oauth"


class GitHubOAuthService:
    """Service for GitHub OAuth integration"""

    @staticmethod
    def get_authorization_url(state: str) -> str:
        """Generate GitHub OAuth authorization URL

        Args:
            state: CSRF protection state token

        Returns:
            GitHub OAuth authorization URL
        """
        params = {
            "client_id": settings.github_client_id,
            "redirect_uri": settings.github_redirect_uri,
            "scope": "repo,user",  # Scopes needed for listing repos and user info
            "state": state,
        }
        url = f"{GITHUB_OAUTH_URL}/authorize?"
        url += "&".join([f"{k}={v}" for k, v in params.items()])
        return url

    @staticmethod
    async def exchange_code_for_token(code: str) -> Optional[GitHubCredentials]:
        """Exchange authorization code for access token

        Args:
            code: Authorization code from GitHub

        Returns:
            GitHubCredentials with access token, or None if exchange failed
        """
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    f"{GITHUB_OAUTH_URL}/access_token",
                    params={
                        "client_id": settings.github_client_id,
                        "client_secret": settings.github_client_secret,
                        "code": code,
                    },
                    headers={"Accept": "application/json"},
                    timeout=10,
                )
                response.raise_for_status()
                data = response.json()

                if "error" in data:
                    logger.error("github_token_exchange_error", error=data.get("error_description"))
                    return None

                credentials = GitHubCredentials(
                    access_token=data.get("access_token"),
                    refresh_token=data.get("refresh_token"),
                    token_type=data.get("token_type", "bearer"),
                    expires_at=data.get("expires_in"),  # Seconds until expiration
                )
                logger.info("github_token_exchanged", user_id="unknown")
                return credentials

            except Exception as e:
                logger.error("github_token_exchange_exception", error=str(e))
                return None

    @staticmethod
    async def get_user_info(access_token: str) -> Optional[GitHubUser]:
        """Fetch user information from GitHub

        Args:
            access_token: GitHub OAuth access token

        Returns:
            GitHubUser with user information, or None if fetch failed
        """
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(
                    f"{GITHUB_API_URL}/user",
                    headers={
                        "Authorization": f"Bearer {access_token}",
                        "Accept": "application/vnd.github.v3+json",
                    },
                    timeout=10,
                )
                response.raise_for_status()
                data = response.json()

                user = GitHubUser(
                    id=data.get("id"),
                    login=data.get("login"),
                    email=data.get("email"),
                    avatar_url=data.get("avatar_url"),
                    bio=data.get("bio"),
                    location=data.get("location"),
                    public_repos=data.get("public_repos", 0),
                )
                logger.info("github_user_fetched", github_user_id=user.id)
                return user

            except Exception as e:
                logger.error("github_user_fetch_exception", error=str(e))
                return None

    @staticmethod
    async def get_user_repos(access_token: str, page: int = 1, per_page: int = 100) -> Optional[list[GitHubRepo]]:
        """Fetch user's repositories from GitHub

        Args:
            access_token: GitHub OAuth access token
            page: Pagination page number
            per_page: Results per page

        Returns:
            List of GitHubRepo, or None if fetch failed
        """
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(
                    f"{GITHUB_API_URL}/user/repos",
                    headers={
                        "Authorization": f"Bearer {access_token}",
                        "Accept": "application/vnd.github.v3+json",
                    },
                    params={
                        "per_page": per_page,
                        "page": page,
                        "sort": "updated",
                        "direction": "desc",
                    },
                    timeout=10,
                )
                response.raise_for_status()
                data = response.json()

                repos = [
                    GitHubRepo(
                        id=repo.get("id"),
                        name=repo.get("name"),
                        full_name=repo.get("full_name"),
                        url=repo.get("clone_url", repo.get("html_url")),
                        private=repo.get("private", False),
                        description=repo.get("description"),
                        language=repo.get("language"),
                        default_branch=repo.get("default_branch", "main"),
                        html_url=repo.get("html_url"),
                    )
                    for repo in data
                ]
                logger.info("github_repos_fetched", count=len(repos))
                return repos

            except Exception as e:
                logger.error("github_repos_fetch_exception", error=str(e))
                return None

    @staticmethod
    def generate_webhook_secret() -> str:
        """Generate a random webhook secret for GitHub webhook signature verification

        Returns:
            Random 32-character hex string
        """
        import secrets
        return secrets.token_hex(16)

    @staticmethod
    def verify_webhook_signature(payload: bytes, signature: str, secret: str) -> bool:
        """Verify GitHub webhook signature

        Args:
            payload: Raw request body bytes
            signature: GitHub signature from X-Hub-Signature-256 header
            secret: Webhook secret

        Returns:
            True if signature is valid, False otherwise
        """
        expected_signature = "sha256=" + hmac.new(
            secret.encode(),
            payload,
            hashlib.sha256
        ).hexdigest()

        return hmac.compare_digest(signature, expected_signature)


class GitHubIntegrationService:
    """Service for managing GitHub integrations in database"""

    @staticmethod
    async def create_integration(
        db: AsyncSession,
        user_id: int,
        credentials: GitHubCredentials,
        user_info: GitHubUser,
    ) -> GitHubIntegration:
        """Create or update GitHub integration for user

        Args:
            db: Database session
            user_id: PodRover user ID
            credentials: GitHub OAuth credentials
            user_info: GitHub user information

        Returns:
            GitHubIntegration record
        """
        # Check if integration already exists
        stmt = select(GitHubIntegration).where(
            GitHubIntegration.user_id == user_id
        )
        result = await db.execute(stmt)
        existing = result.scalar_one_or_none()

        if existing:
            # Update existing integration
            existing.access_token = credentials.access_token
            existing.refresh_token = credentials.refresh_token
            existing.expires_at = (
                datetime.utcnow() + timedelta(seconds=credentials.expires_at)
                if credentials.expires_at
                else None
            )
            existing.last_used = datetime.utcnow()
            await db.commit()
            logger.info("github_integration_updated", user_id=user_id, github_user_id=user_info.id)
            return existing

        # Create new integration
        integration = GitHubIntegration(
            user_id=user_id,
            access_token=credentials.access_token,
            refresh_token=credentials.refresh_token,
            expires_at=(
                datetime.utcnow() + timedelta(seconds=credentials.expires_at)
                if credentials.expires_at
                else None
            ),
            github_user_id=str(user_info.id),
            github_username=user_info.login,
            github_email=user_info.email,
            avatar_url=user_info.avatar_url,
            connected_at=datetime.utcnow(),
            last_used=datetime.utcnow(),
        )
        db.add(integration)
        await db.commit()
        logger.info("github_integration_created", user_id=user_id, github_user_id=user_info.id)
        return integration

    @staticmethod
    async def get_integration(
        db: AsyncSession,
        user_id: int,
    ) -> Optional[GitHubIntegration]:
        """Get GitHub integration for user

        Args:
            db: Database session
            user_id: PodRover user ID

        Returns:
            GitHubIntegration record or None
        """
        stmt = select(GitHubIntegration).where(
            GitHubIntegration.user_id == user_id
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def delete_integration(
        db: AsyncSession,
        user_id: int,
    ) -> bool:
        """Delete GitHub integration for user

        Args:
            db: Database session
            user_id: PodRover user ID

        Returns:
            True if integration was deleted, False if not found
        """
        integration = await GitHubIntegrationService.get_integration(db, user_id)
        if not integration:
            return False

        await db.delete(integration)
        await db.commit()
        logger.info("github_integration_deleted", user_id=user_id)
        return True


class GitHubWebhookService:
    """Service for managing GitHub webhooks"""

    @staticmethod
    async def register_webhook(
        access_token: str,
        owner: str,
        repo: str,
        webhook_url: str,
        webhook_secret: str,
        events: list[str] = None,
    ) -> Optional[dict]:
        """Register a webhook with GitHub repository

        Args:
            access_token: GitHub OAuth access token
            owner: Repository owner
            repo: Repository name
            webhook_url: URL where GitHub will send webhook events
            webhook_secret: Secret for webhook signature verification
            events: List of GitHub events to subscribe to (default: ["push"])

        Returns:
            Webhook configuration dict with id and url, or None if registration failed
        """
        if events is None:
            events = ["push"]

        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    f"{GITHUB_API_URL}/repos/{owner}/{repo}/hooks",
                    headers={
                        "Authorization": f"Bearer {access_token}",
                        "Accept": "application/vnd.github.v3+json",
                    },
                    json={
                        "name": "web",
                        "active": True,
                        "events": events,
                        "config": {
                            "url": webhook_url,
                            "content_type": "json",
                            "secret": webhook_secret,
                            "insecure_ssl": "0",
                        },
                    },
                    timeout=10,
                )
                response.raise_for_status()
                data = response.json()

                logger.info(
                    "github_webhook_registered",
                    repo=f"{owner}/{repo}",
                    webhook_id=data.get("id"),
                )

                return {
                    "id": data.get("id"),
                    "url": data.get("url"),
                    "active": data.get("active"),
                }

            except Exception as e:
                logger.error(
                    "github_webhook_registration_failed",
                    repo=f"{owner}/{repo}",
                    error=str(e),
                )
                return None

    @staticmethod
    async def unregister_webhook(
        access_token: str,
        owner: str,
        repo: str,
        webhook_id: int,
    ) -> bool:
        """Unregister a webhook from GitHub repository

        Args:
            access_token: GitHub OAuth access token
            owner: Repository owner
            repo: Repository name
            webhook_id: GitHub webhook ID to delete

        Returns:
            True if unregistration succeeded, False otherwise
        """
        async with httpx.AsyncClient() as client:
            try:
                response = await client.delete(
                    f"{GITHUB_API_URL}/repos/{owner}/{repo}/hooks/{webhook_id}",
                    headers={
                        "Authorization": f"Bearer {access_token}",
                        "Accept": "application/vnd.github.v3+json",
                    },
                    timeout=10,
                )
                response.raise_for_status()

                logger.info(
                    "github_webhook_unregistered",
                    repo=f"{owner}/{repo}",
                    webhook_id=webhook_id,
                )
                return True

            except Exception as e:
                logger.error(
                    "github_webhook_unregistration_failed",
                    repo=f"{owner}/{repo}",
                    webhook_id=webhook_id,
                    error=str(e),
                )
                return False

    @staticmethod
    async def get_webhooks(
        access_token: str,
        owner: str,
        repo: str,
    ) -> Optional[list[dict]]:
        """Get list of webhooks for a repository

        Args:
            access_token: GitHub OAuth access token
            owner: Repository owner
            repo: Repository name

        Returns:
            List of webhook configurations, or None if fetch failed
        """
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(
                    f"{GITHUB_API_URL}/repos/{owner}/{repo}/hooks",
                    headers={
                        "Authorization": f"Bearer {access_token}",
                        "Accept": "application/vnd.github.v3+json",
                    },
                    timeout=10,
                )
                response.raise_for_status()
                data = response.json()

                webhooks = [
                    {
                        "id": hook.get("id"),
                        "url": hook.get("url"),
                        "active": hook.get("active"),
                        "events": hook.get("events", []),
                    }
                    for hook in data
                ]

                logger.info(
                    "github_webhooks_fetched",
                    repo=f"{owner}/{repo}",
                    webhook_count=len(webhooks),
                )
                return webhooks

            except Exception as e:
                logger.error(
                    "github_webhooks_fetch_failed",
                    repo=f"{owner}/{repo}",
                    error=str(e),
                )
                return None
