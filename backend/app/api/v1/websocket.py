"""WebSocket endpoints for real-time updates"""
import asyncio
import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.database import get_db
from app.security import get_current_user
from app.models import User, App, Build
from app.services.websocket import connection_manager, WebSocketHeartbeat, MessageFilter
from app.schemas.websocket import (
    DeploymentStatusMessage,
    DeploymentLogMessage,
    BuildLogMessage,
    MetricsMessage,
    ErrorMessage,
    PongMessage,
)
import structlog

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/ws", tags=["websocket"])


@router.websocket("/deployments/{app_id}")
async def websocket_deployments(
    websocket: WebSocket,
    app_id: int,
    db: AsyncSession = Depends(get_db),
) -> None:
    """WebSocket endpoint for deployment progress and logs

    Clients can subscribe to real-time deployment updates for an app.
    Messages include deployment status, logs, and progress updates.

    Topic: deployment:{app_id}
    """
    topic = f"deployment:{app_id}"

    # Verify app exists
    stmt = select(App).where(App.id == app_id)
    result = await db.execute(stmt)
    app = result.scalar_one_or_none()

    if not app:
        await websocket.close(code=4004, reason="App not found")
        return

    # Accept connection
    await connection_manager.connect(websocket, topic)

    # Send recent history to client
    history = connection_manager.get_history(topic, limit=50)
    for message in history:
        await connection_manager.broadcast_to_client(websocket, message)

    logger.info(
        "websocket_deployment_connected",
        app_id=app_id,
        topic=topic,
        subscribers=connection_manager.get_subscriber_count(topic),
    )

    try:
        # Start heartbeat task
        heartbeat_task = asyncio.create_task(
            WebSocketHeartbeat.start_heartbeat(websocket, topic)
        )

        while True:
            # Receive and echo messages (for keep-alive)
            data = await websocket.receive_text()

            if data:
                message = json.loads(data)

                # Handle pong response
                if message.get("type") == "pong":
                    logger.debug("websocket_pong_received", topic=topic)
                    continue

                # Echo received messages back
                await connection_manager.broadcast_to_client(
                    websocket,
                    {"type": "ack", "timestamp": None},
                )

    except WebSocketDisconnect:
        connection_manager.disconnect(websocket, topic)
        logger.info(
            "websocket_deployment_disconnected",
            app_id=app_id,
            topic=topic,
            subscribers=connection_manager.get_subscriber_count(topic),
        )

    except Exception as e:
        logger.error(
            "websocket_deployment_error",
            app_id=app_id,
            topic=topic,
            error=str(e),
        )
        connection_manager.disconnect(websocket, topic)


@router.websocket("/builds/{job_id}")
async def websocket_builds(
    websocket: WebSocket,
    job_id: str,
) -> None:
    """WebSocket endpoint for build logs and progress

    Clients can subscribe to real-time build updates.
    Messages include build logs, status changes, and progress.

    Topic: build:{job_id}
    """
    topic = f"build:{job_id}"

    await connection_manager.connect(websocket, topic)

    # Send recent history to client
    history = connection_manager.get_history(topic, limit=100)
    for message in history:
        await connection_manager.broadcast_to_client(websocket, message)

    logger.info(
        "websocket_build_connected",
        job_id=job_id,
        topic=topic,
        subscribers=connection_manager.get_subscriber_count(topic),
    )

    try:
        # Start heartbeat
        heartbeat_task = asyncio.create_task(
            WebSocketHeartbeat.start_heartbeat(websocket, topic)
        )

        while True:
            data = await websocket.receive_text()

            if data:
                message = json.loads(data)

                # Handle pong
                if message.get("type") == "pong":
                    logger.debug("websocket_pong_received", topic=topic)
                    continue

                # Echo ack
                await connection_manager.broadcast_to_client(
                    websocket,
                    {"type": "ack", "timestamp": None},
                )

    except WebSocketDisconnect:
        connection_manager.disconnect(websocket, topic)
        logger.info(
            "websocket_build_disconnected",
            job_id=job_id,
            topic=topic,
            subscribers=connection_manager.get_subscriber_count(topic),
        )

    except Exception as e:
        logger.error(
            "websocket_build_error",
            job_id=job_id,
            topic=topic,
            error=str(e),
        )
        connection_manager.disconnect(websocket, topic)


@router.websocket("/metrics/{app_id}")
async def websocket_metrics(
    websocket: WebSocket,
    app_id: int,
    db: AsyncSession = Depends(get_db),
) -> None:
    """WebSocket endpoint for real-time metrics

    Clients can subscribe to real-time container metrics.
    Messages include CPU, memory, disk, and network usage.

    Topic: metrics:{app_id}
    """
    topic = f"metrics:{app_id}"

    # Verify app exists
    stmt = select(App).where(App.id == app_id)
    result = await db.execute(stmt)
    app = result.scalar_one_or_none()

    if not app:
        await websocket.close(code=4004, reason="App not found")
        return

    await connection_manager.connect(websocket, topic)

    # Send recent history to client
    history = connection_manager.get_history(topic, limit=50)
    for message in history:
        await connection_manager.broadcast_to_client(websocket, message)

    logger.info(
        "websocket_metrics_connected",
        app_id=app_id,
        topic=topic,
        subscribers=connection_manager.get_subscriber_count(topic),
    )

    try:
        # Start heartbeat
        heartbeat_task = asyncio.create_task(
            WebSocketHeartbeat.start_heartbeat(websocket, topic)
        )

        while True:
            data = await websocket.receive_text()

            if data:
                message = json.loads(data)

                # Handle pong
                if message.get("type") == "pong":
                    logger.debug("websocket_pong_received", topic=topic)
                    continue

                # Echo ack
                await connection_manager.broadcast_to_client(
                    websocket,
                    {"type": "ack", "timestamp": None},
                )

    except WebSocketDisconnect:
        connection_manager.disconnect(websocket, topic)
        logger.info(
            "websocket_metrics_disconnected",
            app_id=app_id,
            topic=topic,
            subscribers=connection_manager.get_subscriber_count(topic),
        )

    except Exception as e:
        logger.error(
            "websocket_metrics_error",
            app_id=app_id,
            topic=topic,
            error=str(e),
        )
        connection_manager.disconnect(websocket, topic)


@router.get("/status")
async def websocket_status() -> dict:
    """Get WebSocket connection status and active topics

    Returns:
        Dict with active topics and subscriber counts
    """
    topics = connection_manager.get_topics()
    total_subscribers = sum(topics.values())

    logger.info(
        "websocket_status_requested",
        total_subscribers=total_subscribers,
        active_topics=len(topics),
    )

    return {
        "active_topics": topics,
        "total_subscribers": total_subscribers,
        "active_topics_count": len(topics),
    }
