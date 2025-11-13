"""Cloud Native Buildpacks (pack CLI) integration service"""
import subprocess
import asyncio
from typing import Optional, Callable
from pathlib import Path
import structlog

from app.config import settings

logger = structlog.get_logger(__name__)


class BuildpackException(Exception):
    """Exception raised by buildpack operations"""
    pass


class CloudNativeBuildpackService:
    """Service for building container images using Cloud Native Buildpacks"""

    @staticmethod
    async def build_image(
        source_dir: str,
        image_name: str,
        buildpack_uri: str,
        log_callback: Optional[Callable[[str], None]] = None,
    ) -> bool:
        """Build a container image using pack CLI and Cloud Native Buildpacks

        Args:
            source_dir: Local path to application source code
            image_name: Name for the built image (e.g., localhost:5000/myapp:v1)
            buildpack_uri: Buildpack URI (e.g., heroku/nodejs)
            log_callback: Optional callback function to receive build logs

        Returns:
            True if build succeeded, False if build failed

        Raises:
            BuildpackException: If pack CLI not found or other errors
        """
        try:
            # Verify source directory exists
            if not Path(source_dir).is_dir():
                raise BuildpackException(f"Source directory not found: {source_dir}")

            # Verify pack CLI exists
            if not Path(settings.pack_cli_path).is_file():
                raise BuildpackException(f"pack CLI not found at {settings.pack_cli_path}")

            logger.info(
                "buildpack_build_started",
                image=image_name,
                buildpack=buildpack_uri,
                source=source_dir,
            )

            # Build command: pack build <image> --path <source> --builder <builder>
            # Using heroku/builder as default builder
            command = [
                settings.pack_cli_path,
                "build",
                image_name,
                "--path", source_dir,
                "--builder", "heroku/builder:latest",
                "--buildpack", buildpack_uri,
                "--verbose",
            ]

            # Run pack build as async subprocess
            process = await asyncio.create_subprocess_exec(
                *command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT,
            )

            # Stream output to log callback
            while True:
                line = await process.stdout.readline()
                if not line:
                    break

                log_line = line.decode().rstrip()
                logger.debug("buildpack_output", line=log_line)

                if log_callback:
                    log_callback(log_line)

            # Wait for process to complete
            returncode = await process.wait()

            if returncode == 0:
                logger.info(
                    "buildpack_build_succeeded",
                    image=image_name,
                    returncode=returncode,
                )
                return True
            else:
                logger.error(
                    "buildpack_build_failed",
                    image=image_name,
                    returncode=returncode,
                )
                return False

        except Exception as e:
            logger.error(
                "buildpack_build_exception",
                image=image_name,
                error=str(e),
            )
            raise BuildpackException(f"Failed to build image: {str(e)}")

    @staticmethod
    async def push_image(
        image_name: str,
        registry_url: str,
        log_callback: Optional[Callable[[str], None]] = None,
    ) -> bool:
        """Push built image to container registry (placeholder)

        Args:
            image_name: Image name (e.g., localhost:5000/myapp:v1)
            registry_url: Container registry URL
            log_callback: Optional callback for operation logs

        Returns:
            True if push succeeded, False otherwise
        """
        try:
            logger.info(
                "image_push_started",
                image=image_name,
                registry=registry_url,
            )

            # TODO: Implement actual image push using podman/docker CLI
            # This would:
            # 1. Tag image with registry URL
            # 2. Run: podman push [image] [registry]
            # 3. Stream output and return result

            logger.info(
                "image_push_placeholder",
                image=image_name,
                registry=registry_url,
            )
            return True

        except Exception as e:
            logger.error(
                "image_push_exception",
                image=image_name,
                error=str(e),
            )
            return False

    @staticmethod
    async def list_builders() -> list[str]:
        """List available builders from pack CLI

        Returns:
            List of available builder names
        """
        try:
            # Run: pack builder suggest
            command = [settings.pack_cli_path, "builder", "suggest"]

            process = await asyncio.create_subprocess_exec(
                *command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout, _ = await process.communicate()
            builders = [line.strip() for line in stdout.decode().split("\n") if line.strip()]

            logger.info("builders_listed", count=len(builders))
            return builders

        except Exception as e:
            logger.error("list_builders_exception", error=str(e))
            return []

    @staticmethod
    async def inspect_image(image_name: str) -> Optional[dict]:
        """Inspect built image metadata

        Args:
            image_name: Image name to inspect

        Returns:
            Dict with image metadata, or None if inspection failed
        """
        try:
            # TODO: Implement actual image inspection using podman inspect
            logger.info("image_inspect_placeholder", image=image_name)
            return {
                "image": image_name,
                "created": None,
                "size": None,
                "layers": [],
            }

        except Exception as e:
            logger.error("inspect_image_exception", image=image_name, error=str(e))
            return None


class BuildpackLayerCacheService:
    """Service for managing layer cache for faster rebuilds"""

    @staticmethod
    async def get_cache_size(image_name: str) -> int:
        """Get size of cached layers for an image

        Args:
            image_name: Image name

        Returns:
            Size in bytes
        """
        # TODO: Implement actual cache size calculation
        logger.info("cache_size_placeholder", image=image_name)
        return 0

    @staticmethod
    async def clear_cache(image_name: str) -> bool:
        """Clear cached layers for an image

        Args:
            image_name: Image name

        Returns:
            True if cache cleared, False otherwise
        """
        try:
            logger.info("cache_clear_started", image=image_name)
            # TODO: Implement actual cache clearing
            logger.info("cache_cleared", image=image_name)
            return True

        except Exception as e:
            logger.error("cache_clear_exception", image=image_name, error=str(e))
            return False
