"""Build job queue management service"""
from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Callable
from uuid import uuid4
import structlog
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.models import Build

logger = structlog.get_logger(__name__)


class BuildStatus(str, Enum):
    """Build job status"""
    QUEUED = "queued"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class BuildJob:
    """Build job definition"""
    id: str = field(default_factory=lambda: str(uuid4()))
    app_id: int  # PodRover app ID
    repo_url: str  # Git repository URL
    branch: str  # Git branch to build
    commit_sha: str  # Commit SHA to build
    language: str  # Detected programming language
    buildpack: str  # CNB buildpack to use
    status: BuildStatus = BuildStatus.QUEUED
    created_at: datetime = field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    logs: str = ""  # Build logs
    error: Optional[str] = None


class BuildQueueService:
    """Service for managing build job queue"""

    # In-memory queue (production would use Redis or persistent queue)
    _queue: list[BuildJob] = []
    _jobs_by_id: dict[str, BuildJob] = {}
    _current_job: Optional[BuildJob] = None

    @classmethod
    async def enqueue_build(
        cls,
        app_id: int,
        repo_url: str,
        branch: str,
        commit_sha: str,
        language: str,
        buildpack: str,
        db: AsyncSession,
    ) -> BuildJob:
        """Enqueue a new build job

        Args:
            app_id: PodRover app ID
            repo_url: Git repository URL
            branch: Git branch to build
            commit_sha: Commit SHA to build
            language: Detected programming language
            buildpack: CNB buildpack to use
            db: Database session

        Returns:
            BuildJob added to queue
        """
        job = BuildJob(
            app_id=app_id,
            repo_url=repo_url,
            branch=branch,
            commit_sha=commit_sha,
            language=language,
            buildpack=buildpack,
            status=BuildStatus.QUEUED,
        )

        cls._queue.append(job)
        cls._jobs_by_id[job.id] = job

        logger.info(
            "build_job_enqueued",
            job_id=job.id,
            app_id=app_id,
            queue_length=len(cls._queue),
        )

        # Create Build record in database
        build = Build(
            app_id=app_id,
            commit_sha=commit_sha,
            branch=branch,
            status="queued",
            logs="",
            external_job_id=job.id,
        )
        db.add(build)
        await db.commit()

        return job

    @classmethod
    async def dequeue_build(cls) -> Optional[BuildJob]:
        """Get next build job from queue

        Returns:
            Next BuildJob to process, or None if queue empty
        """
        if not cls._queue:
            return None

        job = cls._queue.pop(0)
        job.status = BuildStatus.IN_PROGRESS
        job.started_at = datetime.utcnow()

        logger.info(
            "build_job_dequeued",
            job_id=job.id,
            app_id=job.app_id,
            queue_length=len(cls._queue),
        )

        return job

    @classmethod
    async def get_job_status(cls, job_id: str) -> Optional[BuildJob]:
        """Get status of a build job

        Args:
            job_id: Build job ID

        Returns:
            BuildJob if found, None otherwise
        """
        return cls._jobs_by_id.get(job_id)

    @classmethod
    async def update_job_logs(cls, job_id: str, logs: str) -> bool:
        """Update build job logs

        Args:
            job_id: Build job ID
            logs: Log content to append

        Returns:
            True if updated, False if job not found
        """
        job = cls._jobs_by_id.get(job_id)
        if not job:
            return False

        job.logs += logs + "\n"
        logger.debug("build_job_logs_updated", job_id=job_id, log_length=len(job.logs))
        return True

    @classmethod
    async def complete_build(
        cls,
        job_id: str,
        status: BuildStatus,
        error: Optional[str] = None,
        db: AsyncSession = None,
    ) -> bool:
        """Mark build job as completed

        Args:
            job_id: Build job ID
            status: Final build status
            error: Error message if failed
            db: Database session for updating Build record

        Returns:
            True if completed, False if job not found
        """
        job = cls._jobs_by_id.get(job_id)
        if not job:
            return False

        job.status = status
        job.completed_at = datetime.utcnow()
        job.error = error

        logger.info(
            "build_job_completed",
            job_id=job_id,
            app_id=job.app_id,
            status=status.value,
            error=error,
        )

        # Update Build record in database if session provided
        if db:
            stmt = select(Build).where(Build.external_job_id == job_id)
            result = await db.execute(stmt)
            build = result.scalar_one_or_none()

            if build:
                build.status = status.value
                build.logs = job.logs
                if error:
                    build.logs += f"\n\nError: {error}"
                await db.commit()

        return True

    @classmethod
    async def get_queue_status(cls) -> dict:
        """Get current queue status

        Returns:
            Dict with queue statistics
        """
        total_queued = len([j for j in cls._queue if j.status == BuildStatus.QUEUED])
        total_in_progress = len([j for j in cls._queue if j.status == BuildStatus.IN_PROGRESS])
        total_completed = len([j for j in cls._jobs_by_id.values() if j.status == BuildStatus.COMPLETED])
        total_failed = len([j for j in cls._jobs_by_id.values() if j.status == BuildStatus.FAILED])

        return {
            "queued": total_queued,
            "in_progress": total_in_progress,
            "completed": total_completed,
            "failed": total_failed,
            "total_jobs": len(cls._jobs_by_id),
        }

    @classmethod
    async def cancel_build(cls, job_id: str) -> bool:
        """Cancel a pending build job

        Args:
            job_id: Build job ID

        Returns:
            True if cancelled, False if job not found or already started
        """
        job = cls._jobs_by_id.get(job_id)
        if not job:
            return False

        if job.status != BuildStatus.QUEUED:
            return False

        # Remove from queue
        cls._queue = [j for j in cls._queue if j.id != job_id]
        job.status = BuildStatus.CANCELLED

        logger.info("build_job_cancelled", job_id=job_id, app_id=job.app_id)
        return True

    @classmethod
    async def get_app_builds(cls, app_id: int, limit: int = 10) -> list[BuildJob]:
        """Get recent builds for an app

        Args:
            app_id: PodRover app ID
            limit: Maximum number of builds to return

        Returns:
            List of BuildJob for the app, sorted by creation time
        """
        app_builds = [
            j for j in cls._jobs_by_id.values()
            if j.app_id == app_id
        ]
        # Sort by created_at descending
        app_builds.sort(key=lambda x: x.created_at, reverse=True)
        return app_builds[:limit]
