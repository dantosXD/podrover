"""Tests for Podman service"""
import pytest
from app.services.podman import PodmanService
from app.services.health import HealthChecker
from tests.mocks.podman import MockPodmanService
import asyncio


def test_podman_service_interface():
    """Test PodmanService has required methods"""
    # Check that the abstract base class has all required methods
    assert hasattr(PodmanService, 'create_container')
    assert hasattr(PodmanService, 'start_container')
    assert hasattr(PodmanService, 'stop_container')
    assert hasattr(PodmanService, 'delete_container')
    assert hasattr(PodmanService, 'get_container_status')
    assert hasattr(PodmanService, 'get_container_logs')
    assert hasattr(PodmanService, 'create_volume')
    assert hasattr(PodmanService, 'delete_volume')


@pytest.mark.asyncio
async def test_mock_podman_create_container():
    """Test MockPodmanService create_container"""
    service = MockPodmanService()

    container_id = await service.create_container(
        name="test-app",
        image="nginx:latest",
        environment={"KEY": "value"},
    )

    assert container_id is not None
    assert container_id.startswith("mock-")
    assert container_id in service.containers
    assert service.containers[container_id]["name"] == "test-app"


@pytest.mark.asyncio
async def test_mock_podman_container_lifecycle():
    """Test full container lifecycle with mock"""
    service = MockPodmanService()

    # Create
    container_id = await service.create_container("test", "nginx:latest")
    assert await service.get_container_status(container_id) == "created"

    # Start
    assert await service.start_container(container_id) is True
    assert await service.get_container_status(container_id) == "running"

    # Stop
    assert await service.stop_container(container_id) is True
    assert await service.get_container_status(container_id) == "exited"

    # Delete
    assert await service.delete_container(container_id) is True
    assert container_id not in service.containers


@pytest.mark.asyncio
async def test_health_check_http():
    """Test HTTP health check"""
    checker = HealthChecker()

    # This should timeout/fail since no real server
    result = await checker.check_http("http://localhost:9999", timeout=1)
    assert result is False


@pytest.mark.asyncio
async def test_health_check_tcp():
    """Test TCP health check"""
    checker = HealthChecker()

    # This should fail since no server listening
    result = await checker.check_tcp("localhost", 9999, timeout=1)
    assert result is False
