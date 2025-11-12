"""Tests for Podman service"""
import pytest
from app.services.podman import PodmanService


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
