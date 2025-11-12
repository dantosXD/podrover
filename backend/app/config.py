"""Application configuration from environment variables"""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    # Database
    database_url: str = "postgresql+asyncpg://podrover:podrover@localhost:5432/podrover"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Security
    secret_key: str = "change-me-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # Server
    debug: bool = False
    log_level: str = "INFO"
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # Frontend
    frontend_url: str = "http://localhost:3000"

    # CORS
    cors_origins: str = "http://localhost:3000,http://localhost:8000"

    # Podman
    podman_sock: str = "/run/user/1000/podman/podman.sock"

    # Build system
    pack_cli_path: str = "/usr/local/bin/pack"

    # Monitoring
    prometheus_url: str = "http://localhost:9090"

    class Config:
        env_file = ".env"
        case_sensitive = False

    @property
    def cors_origins_list(self) -> list[str]:
        """Get CORS origins as list"""
        return [o.strip() for o in self.cors_origins.split(",")]


# Create settings instance (will use .env file if present)
settings = Settings()
