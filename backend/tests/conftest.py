"""Pytest configuration and fixtures"""
import pytest
import asyncio
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    create_async_engine,
    async_sessionmaker
)
from httpx import AsyncClient

from app.models import Base
from app.database import get_db
from main import app


@pytest.fixture(scope="function")
async def async_db() -> AsyncGenerator[AsyncSession, None]:
    """Create async database session for testing with in-memory SQLite"""
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        echo=False,
        future=True,
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async_session = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False
    )

    async with async_session() as session:
        yield session

    await engine.dispose()


@pytest.fixture
async def app_with_test_db(async_db: AsyncSession):
    """Create test app with test database dependency injection"""
    async def override_get_db():
        yield async_db

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client

    app.dependency_overrides.clear()


# Keep async_client for backwards compatibility
async_client = app_with_test_db


@pytest.fixture(scope="function")
def test_user_data() -> dict:
    """Test user data"""
    return {
        "email": "test@example.com",
        "username": "testuser",
        "password": "SecurePassword123!",
    }


@pytest.fixture(scope="function")
def test_app_data() -> dict:
    """Test app data"""
    return {
        "name": "test-app",
        "domain": "test-app.example.com",
        "description": "Test application",
    }


@pytest.fixture(scope="function")
def mock_podman_client():
    """Mock Podman client"""
    from unittest.mock import AsyncMock
    client = AsyncMock()
    client.containers = AsyncMock()
    client.pods = AsyncMock()
    client.images = AsyncMock()
    client.volumes = AsyncMock()
    return client
