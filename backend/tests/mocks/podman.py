"""Mock Podman service for testing"""
from typing import Optional, Dict
from app.services.podman import PodmanService
import uuid


class MockPodmanService(PodmanService):
    """Mock Podman service for testing"""

    def __init__(self):
        """Initialize mock service"""
        self.containers: Dict[str, Dict] = {}
        self.volumes: Dict[str, str] = {}

    async def create_container(
        self,
        name: str,
        image: str,
        environment: Optional[Dict[str, str]] = None,
        ports: Optional[Dict[int, int]] = None,
        volumes: Optional[Dict[str, str]] = None,
    ) -> str:
        """Create mock container"""
        container_id = f"mock-{uuid.uuid4().hex[:12]}"
        self.containers[container_id] = {
            "name": name,
            "image": image,
            "status": "created",
            "environment": environment or {},
            "ports": ports or {},
            "volumes": volumes or {},
            "logs": "",
        }
        return container_id

    async def start_container(self, container_id: str) -> bool:
        """Start mock container"""
        if container_id in self.containers:
            self.containers[container_id]["status"] = "running"
            return True
        return False

    async def stop_container(self, container_id: str) -> bool:
        """Stop mock container"""
        if container_id in self.containers:
            self.containers[container_id]["status"] = "exited"
            return True
        return False

    async def delete_container(self, container_id: str) -> bool:
        """Delete mock container"""
        if container_id in self.containers:
            del self.containers[container_id]
            return True
        return False

    async def get_container_status(self, container_id: str) -> str:
        """Get mock container status"""
        if container_id in self.containers:
            return self.containers[container_id]["status"]
        return "unknown"

    async def get_container_logs(self, container_id: str) -> str:
        """Get mock container logs"""
        if container_id in self.containers:
            return self.containers[container_id].get("logs", "")
        return ""

    async def create_volume(self, name: str) -> str:
        """Create mock volume"""
        self.volumes[name] = f"/var/lib/containers/storage/volumes/{name}"
        return name

    async def delete_volume(self, name: str) -> bool:
        """Delete mock volume"""
        if name in self.volumes:
            del self.volumes[name]
            return True
        return False
