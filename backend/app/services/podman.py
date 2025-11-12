"""Podman container service wrapper"""
from typing import Optional, Dict, Any
from abc import ABC, abstractmethod
import structlog

logger = structlog.get_logger(__name__)


class PodmanService(ABC):
    """Abstract Podman service interface"""

    @abstractmethod
    async def create_container(
        self,
        name: str,
        image: str,
        environment: Optional[Dict[str, str]] = None,
        ports: Optional[Dict[int, int]] = None,
        volumes: Optional[Dict[str, str]] = None,
    ) -> str:
        """Create a new container. Returns container ID."""
        pass

    @abstractmethod
    async def start_container(self, container_id: str) -> bool:
        """Start a container. Returns True if successful."""
        pass

    @abstractmethod
    async def stop_container(self, container_id: str) -> bool:
        """Stop a container. Returns True if successful."""
        pass

    @abstractmethod
    async def delete_container(self, container_id: str) -> bool:
        """Delete a container. Returns True if successful."""
        pass

    @abstractmethod
    async def get_container_status(self, container_id: str) -> str:
        """Get container status (running, exited, etc)."""
        pass

    @abstractmethod
    async def get_container_logs(self, container_id: str) -> str:
        """Get container logs."""
        pass

    @abstractmethod
    async def create_volume(self, name: str) -> str:
        """Create a volume. Returns volume name."""
        pass

    @abstractmethod
    async def delete_volume(self, name: str) -> bool:
        """Delete a volume. Returns True if successful."""
        pass


class RealPodmanService(PodmanService):
    """Real Podman implementation using podman-py library"""

    def __init__(self):
        """Initialize Podman service"""
        try:
            import podman
            self.client = podman.PodmanClient()
        except ImportError:
            raise ImportError("podman package not installed")
        except Exception as e:
            logger.error("podman_connection_error", error=str(e))
            raise

    async def create_container(
        self,
        name: str,
        image: str,
        environment: Optional[Dict[str, str]] = None,
        ports: Optional[Dict[int, int]] = None,
        volumes: Optional[Dict[str, str]] = None,
    ) -> str:
        """Create container with real Podman"""
        try:
            container = self.client.containers.create(
                image=image,
                name=name,
                environment=environment or {},
                ports=ports or {},
                volumes=volumes or {},
                user="1000:1000",  # Rootless user
            )
            logger.info("container_created", container_id=container.id, name=name)
            return container.id
        except Exception as e:
            logger.error("container_creation_failed", name=name, error=str(e))
            raise

    async def start_container(self, container_id: str) -> bool:
        """Start container"""
        try:
            container = self.client.containers.get(container_id)
            container.start()
            logger.info("container_started", container_id=container_id)
            return True
        except Exception as e:
            logger.error("container_start_failed", container_id=container_id, error=str(e))
            return False

    async def stop_container(self, container_id: str) -> bool:
        """Stop container"""
        try:
            container = self.client.containers.get(container_id)
            container.stop()
            logger.info("container_stopped", container_id=container_id)
            return True
        except Exception as e:
            logger.error("container_stop_failed", container_id=container_id, error=str(e))
            return False

    async def delete_container(self, container_id: str) -> bool:
        """Delete container"""
        try:
            container = self.client.containers.get(container_id)
            container.remove(force=True)
            logger.info("container_deleted", container_id=container_id)
            return True
        except Exception as e:
            logger.error("container_delete_failed", container_id=container_id, error=str(e))
            return False

    async def get_container_status(self, container_id: str) -> str:
        """Get container status"""
        try:
            container = self.client.containers.get(container_id)
            return container.status
        except Exception as e:
            logger.error("container_status_failed", container_id=container_id, error=str(e))
            return "unknown"

    async def get_container_logs(self, container_id: str) -> str:
        """Get container logs"""
        try:
            container = self.client.containers.get(container_id)
            logs = container.logs(stdout=True, stderr=True)
            return logs.decode() if isinstance(logs, bytes) else logs
        except Exception as e:
            logger.error("container_logs_failed", container_id=container_id, error=str(e))
            return ""

    async def create_volume(self, name: str) -> str:
        """Create volume"""
        try:
            volume = self.client.volumes.create(name=name)
            logger.info("volume_created", volume_name=name)
            return volume.name
        except Exception as e:
            logger.error("volume_creation_failed", volume_name=name, error=str(e))
            raise

    async def delete_volume(self, name: str) -> bool:
        """Delete volume"""
        try:
            volume = self.client.volumes.get(name)
            volume.remove()
            logger.info("volume_deleted", volume_name=name)
            return True
        except Exception as e:
            logger.error("volume_delete_failed", volume_name=name, error=str(e))
            return False
