"""Deployment orchestration and pipeline service"""
import asyncio
from datetime import datetime
from typing import Optional, Callable
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.models import Build, Deployment, App
from app.services.build_queue import BuildQueueService, BuildStatus as QueueBuildStatus
from app.services.buildpack import CloudNativeBuildpackService
from app.services.language_detection import LanguageDetectionService, LanguageDetectionRepository
from app.services.podman import PodmanService, RealPodmanService
from app.services.health import HealthChecker
import structlog

logger = structlog.get_logger(__name__)


class DeploymentPipeline:
    """Orchestrates the complete deployment pipeline from git to running container"""

    @staticmethod
    async def trigger_deployment_from_webhook(
        db: AsyncSession,
        repo_full_name: str,
        git_url: str,
        branch: str,
        commit_sha: str,
        podman_service: PodmanService = None,
    ) -> Optional[dict]:
        """Trigger deployment pipeline from GitHub webhook

        Args:
            db: Database session
            repo_full_name: Repository full name (owner/repo)
            git_url: Git repository clone URL
            branch: Git branch
            commit_sha: Git commit SHA
            podman_service: Podman service (default: RealPodmanService)

        Returns:
            Dict with deployment status, or None if deployment failed to start
        """
        if podman_service is None:
            podman_service = RealPodmanService()

        try:
            # Step 1: Find app associated with this repository
            stmt = select(App).where(
                (App.git_repository == repo_full_name) |
                (App.git_repository == git_url)
            )
            result = await db.execute(stmt)
            app = result.scalar_one_or_none()

            if not app:
                logger.warning(
                    "deployment_no_app_found",
                    repo=repo_full_name,
                    git_url=git_url,
                )
                return None

            logger.info(
                "deployment_triggered",
                app_id=app.id,
                app_name=app.name,
                branch=branch,
                commit=commit_sha,
            )

            # Step 2: Clone repository and detect language
            logger.info("deployment_step_clone", app_id=app.id)
            repo_path = await LanguageDetectionRepository.clone_repository(
                git_url,
                branch=branch,
                shallow=True,
            )

            if not repo_path:
                logger.error("deployment_clone_failed", app_id=app.id, repo=git_url)
                return None

            # Step 3: List files and detect language
            logger.info("deployment_step_detect_language", app_id=app.id)
            files = await LanguageDetectionRepository.list_files_in_repository(repo_path)
            detection_result = LanguageDetectionService.detect(files)

            if not detection_result:
                logger.error(
                    "deployment_language_detection_failed",
                    app_id=app.id,
                    files_count=len(files),
                )
                await LanguageDetectionRepository.cleanup_repository(repo_path)
                return None

            logger.info(
                "deployment_language_detected",
                app_id=app.id,
                language=detection_result.language.value,
                buildpack=detection_result.buildpack,
            )

            # Step 4: Enqueue build job
            logger.info("deployment_step_enqueue_build", app_id=app.id)
            build_job = await BuildQueueService.enqueue_build(
                app_id=app.id,
                repo_url=git_url,
                branch=branch,
                commit_sha=commit_sha,
                language=detection_result.language.value,
                buildpack=detection_result.buildpack,
                db=db,
            )

            logger.info(
                "deployment_build_job_created",
                app_id=app.id,
                job_id=build_job.id,
            )

            # Step 5: Process build asynchronously
            asyncio.create_task(
                DeploymentPipeline.process_build_and_deploy(
                    db=db,
                    app_id=app.id,
                    job_id=build_job.id,
                    repo_path=repo_path,
                    detection_result=detection_result,
                    podman_service=podman_service,
                )
            )

            return {
                "app_id": app.id,
                "app_name": app.name,
                "build_job_id": build_job.id,
                "status": "queued",
                "message": "Build job queued for processing",
            }

        except Exception as e:
            logger.error(
                "deployment_trigger_exception",
                repo=repo_full_name,
                error=str(e),
            )
            return None

    @staticmethod
    async def process_build_and_deploy(
        db: AsyncSession,
        app_id: int,
        job_id: str,
        repo_path: str,
        detection_result,
        podman_service: PodmanService,
    ) -> bool:
        """Process build job and deploy container

        Args:
            db: Database session
            app_id: PodRover app ID
            job_id: Build job ID
            repo_path: Local repository path
            detection_result: Language detection result
            podman_service: Podman service for container operations

        Returns:
            True if deployment succeeded, False otherwise
        """
        try:
            job = await BuildQueueService.dequeue_build()
            if not job:
                logger.error("deployment_dequeue_failed", job_id=job_id)
                return False

            # Step 1: Build image
            logger.info("deployment_step_build_image", app_id=app_id, job_id=job_id)
            image_name = f"localhost:5000/{app_id}-podrover:latest"

            def log_callback(log_line: str):
                """Callback to capture build logs"""
                asyncio.create_task(
                    BuildQueueService.update_job_logs(job_id, log_line)
                )

            build_success = await CloudNativeBuildpackService.build_image(
                source_dir=repo_path,
                image_name=image_name,
                buildpack_uri=detection_result.buildpack,
                log_callback=log_callback,
            )

            if not build_success:
                logger.error(
                    "deployment_build_failed",
                    app_id=app_id,
                    job_id=job_id,
                    image=image_name,
                )
                await BuildQueueService.complete_build(
                    job_id,
                    QueueBuildStatus.FAILED,
                    error="Image build failed",
                    db=db,
                )
                await LanguageDetectionRepository.cleanup_repository(repo_path)
                return False

            logger.info(
                "deployment_image_built",
                app_id=app_id,
                job_id=job_id,
                image=image_name,
            )

            await BuildQueueService.update_job_logs(
                job_id,
                f"Image built successfully: {image_name}"
            )

            # Step 2: Clean up old deployment
            logger.info("deployment_step_cleanup_old", app_id=app_id)
            stmt = select(App).where(App.id == app_id)
            result = await db.execute(stmt)
            app = result.scalar_one()

            if app.container_id:
                try:
                    await podman_service.stop_container(app.container_id)
                    await podman_service.delete_container(app.container_id)
                    logger.info(
                        "deployment_old_container_removed",
                        app_id=app_id,
                        container_id=app.container_id,
                    )
                except Exception as e:
                    logger.warning(
                        "deployment_cleanup_warning",
                        app_id=app_id,
                        error=str(e),
                    )

            # Step 3: Create new container
            logger.info("deployment_step_create_container", app_id=app_id, job_id=job_id)
            container_id = await podman_service.create_container(
                image=image_name,
                name=f"app-{app_id}",
                ports={app.port: app.port},
                environment=app.environment or {},
            )

            if not container_id:
                logger.error("deployment_container_creation_failed", app_id=app_id)
                await BuildQueueService.complete_build(
                    job_id,
                    QueueBuildStatus.FAILED,
                    error="Container creation failed",
                    db=db,
                )
                await LanguageDetectionRepository.cleanup_repository(repo_path)
                return False

            logger.info(
                "deployment_container_created",
                app_id=app_id,
                container_id=container_id,
            )

            await BuildQueueService.update_job_logs(
                job_id,
                f"Container created: {container_id}"
            )

            # Step 4: Start container
            logger.info("deployment_step_start_container", app_id=app_id)
            start_success = await podman_service.start_container(container_id)

            if not start_success:
                logger.error("deployment_container_start_failed", app_id=app_id)
                await podman_service.delete_container(container_id)
                await BuildQueueService.complete_build(
                    job_id,
                    QueueBuildStatus.FAILED,
                    error="Container start failed",
                    db=db,
                )
                await LanguageDetectionRepository.cleanup_repository(repo_path)
                return False

            logger.info("deployment_container_started", app_id=app_id)

            # Step 5: Health check
            logger.info("deployment_step_health_check", app_id=app_id)
            health_checker = HealthChecker()
            health_url = f"http://localhost:{app.port}/health"

            health_check_success = await health_checker.wait_for_health(
                check_func=lambda: health_checker.check_http(health_url),
                max_retries=30,
                retry_delay=2,
            )

            if not health_check_success:
                logger.warning(
                    "deployment_health_check_failed",
                    app_id=app_id,
                    health_url=health_url,
                )
                # Health check failed but container is running
                # Mark as completed anyway but log the warning

            # Step 6: Update app and create deployment record
            logger.info("deployment_step_update_app", app_id=app_id)
            app.container_id = container_id
            app.status = "running"
            app.last_deployed = datetime.utcnow()
            app.last_commit = job.commit_sha

            deployment = Deployment(
                app_id=app_id,
                status="ready" if health_check_success else "running",
                container_id=container_id,
                image_name=image_name,
                deployed_by="webhook",
            )
            db.add(deployment)
            await db.commit()

            logger.info(
                "deployment_complete",
                app_id=app_id,
                container_id=container_id,
                status="ready" if health_check_success else "running",
            )

            await BuildQueueService.complete_build(
                job_id,
                QueueBuildStatus.COMPLETED,
                db=db,
            )

            await BuildQueueService.update_job_logs(
                job_id,
                "Deployment completed successfully"
            )

            # Step 7: Cleanup
            await LanguageDetectionRepository.cleanup_repository(repo_path)

            return True

        except Exception as e:
            logger.error(
                "deployment_process_exception",
                app_id=app_id,
                job_id=job_id,
                error=str(e),
            )
            await BuildQueueService.complete_build(
                job_id,
                QueueBuildStatus.FAILED,
                error=str(e),
                db=db,
            )
            return False

    @staticmethod
    async def get_deployment_status(
        db: AsyncSession,
        app_id: int,
    ) -> Optional[dict]:
        """Get deployment status for an app

        Args:
            db: Database session
            app_id: PodRover app ID

        Returns:
            Dict with deployment status
        """
        try:
            stmt = select(App).where(App.id == app_id)
            result = await db.execute(stmt)
            app = result.scalar_one_or_none()

            if not app:
                return None

            # Get latest deployment
            stmt = select(Deployment).where(Deployment.app_id == app_id).order_by(
                Deployment.created_at.desc()
            ).limit(1)
            result = await db.execute(stmt)
            latest_deployment = result.scalar_one_or_none()

            # Get latest build
            stmt = select(Build).where(Build.app_id == app_id).order_by(
                Build.created_at.desc()
            ).limit(1)
            result = await db.execute(stmt)
            latest_build = result.scalar_one_or_none()

            return {
                "app_id": app_id,
                "app_name": app.name,
                "status": app.status,
                "container_id": app.container_id,
                "last_deployed": app.last_deployed,
                "last_commit": app.last_commit,
                "latest_deployment": {
                    "id": latest_deployment.id,
                    "status": latest_deployment.status,
                    "container_id": latest_deployment.container_id,
                    "created_at": latest_deployment.created_at,
                } if latest_deployment else None,
                "latest_build": {
                    "id": latest_build.id,
                    "status": latest_build.status,
                    "commit_sha": latest_build.commit_sha,
                    "created_at": latest_build.created_at,
                } if latest_build else None,
            }

        except Exception as e:
            logger.error("get_deployment_status_exception", app_id=app_id, error=str(e))
            return None
