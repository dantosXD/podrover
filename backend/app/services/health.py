"""Health check service for containers"""
import asyncio
import httpx
import socket
import structlog
from typing import Optional

logger = structlog.get_logger(__name__)


class HealthChecker:
    """Health checking for containers"""

    async def check_http(
        self,
        url: str,
        timeout: int = 30,
        expected_status: int = 200,
    ) -> bool:
        """Check HTTP endpoint health"""
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.get(url)
                return response.status_code == expected_status
        except Exception as e:
            logger.debug("http_health_check_failed", url=url, error=str(e))
            return False

    async def check_tcp(
        self,
        host: str,
        port: int,
        timeout: int = 5,
    ) -> bool:
        """Check TCP port is open"""
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(host, port),
                timeout=timeout
            )
            writer.close()
            await writer.wait_closed()
            return True
        except Exception as e:
            logger.debug("tcp_health_check_failed", host=host, port=port, error=str(e))
            return False

    async def wait_for_health(
        self,
        check_func,
        max_retries: int = 30,
        retry_delay: int = 1,
    ) -> bool:
        """Wait for health check to pass"""
        for attempt in range(max_retries):
            if await check_func():
                logger.info("health_check_passed", attempt=attempt + 1)
                return True
            if attempt < max_retries - 1:
                await asyncio.sleep(retry_delay)

        logger.warning("health_check_failed", max_retries=max_retries)
        return False
