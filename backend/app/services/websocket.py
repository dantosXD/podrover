"""WebSocket connection management and message broadcasting"""
import asyncio
import json
from typing import Dict, Set, Optional, Callable
from fastapi import WebSocket
from datetime import datetime
import structlog

logger = structlog.get_logger(__name__)


class ConnectionManager:
    """Manages WebSocket connections and broadcasts messages to subscribers"""

    def __init__(self):
        """Initialize connection manager"""
        # Map of topic -> Set of connected websockets
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        # Map of topic -> list of recent messages (for replay on reconnect)
        self.message_history: Dict[str, list[dict]] = {}
        self.history_limit = 100  # Keep last 100 messages per topic

    async def connect(self, websocket: WebSocket, topic: str) -> None:
        """Accept a new WebSocket connection

        Args:
            websocket: WebSocket connection
            topic: Topic to subscribe to (e.g., "deployment:123", "metrics:456")
        """
        await websocket.accept()

        # Add to active connections
        if topic not in self.active_connections:
            self.active_connections[topic] = set()
        self.active_connections[topic].add(websocket)

        logger.info(
            "websocket_client_connected",
            topic=topic,
            subscribers=len(self.active_connections[topic]),
        )

    def disconnect(self, websocket: WebSocket, topic: str) -> None:
        """Remove a WebSocket connection

        Args:
            websocket: WebSocket connection
            topic: Topic subscribed to
        """
        if topic in self.active_connections:
            self.active_connections[topic].discard(websocket)

            # Clean up empty topics
            if not self.active_connections[topic]:
                del self.active_connections[topic]

        logger.info("websocket_client_disconnected", topic=topic)

    async def broadcast(self, topic: str, message: dict) -> None:
        """Broadcast a message to all subscribers of a topic

        Args:
            topic: Topic to broadcast to
            message: Message dict to send
        """
        # Store in history for new connections
        if topic not in self.message_history:
            self.message_history[topic] = []

        self.message_history[topic].append(message)

        # Keep only recent messages
        if len(self.message_history[topic]) > self.history_limit:
            self.message_history[topic].pop(0)

        # Send to all connected subscribers
        if topic in self.active_connections:
            disconnected = set()

            for websocket in self.active_connections[topic]:
                try:
                    await websocket.send_json(message)
                except Exception as e:
                    logger.warning(
                        "websocket_send_failed",
                        topic=topic,
                        error=str(e),
                    )
                    disconnected.add(websocket)

            # Clean up disconnected clients
            for ws in disconnected:
                self.disconnect(ws, topic)

    async def broadcast_to_client(self, websocket: WebSocket, message: dict) -> None:
        """Send a message to a specific client

        Args:
            websocket: WebSocket connection
            message: Message dict to send
        """
        try:
            await websocket.send_json(message)
        except Exception as e:
            logger.error(
                "websocket_send_to_client_failed",
                error=str(e),
            )

    def get_history(self, topic: str, limit: int = 50) -> list[dict]:
        """Get recent message history for a topic

        Args:
            topic: Topic to get history for
            limit: Maximum number of messages to return

        Returns:
            List of recent messages
        """
        if topic not in self.message_history:
            return []

        return self.message_history[topic][-limit:]

    def clear_history(self, topic: str) -> None:
        """Clear message history for a topic

        Args:
            topic: Topic to clear history for
        """
        if topic in self.message_history:
            del self.message_history[topic]

    def get_subscriber_count(self, topic: str) -> int:
        """Get number of connected subscribers for a topic

        Args:
            topic: Topic to check

        Returns:
            Number of connected subscribers
        """
        return len(self.active_connections.get(topic, set()))

    def get_topics(self) -> Dict[str, int]:
        """Get all active topics and their subscriber counts

        Returns:
            Dict of topic -> subscriber count
        """
        return {
            topic: len(subscribers)
            for topic, subscribers in self.active_connections.items()
        }


# Global connection manager instance
connection_manager = ConnectionManager()


class WebSocketHeartbeat:
    """Manages heartbeat (ping/pong) for WebSocket connections to detect stale connections"""

    @staticmethod
    async def start_heartbeat(
        websocket: WebSocket,
        topic: str,
        interval: int = 30,
        timeout: int = 10,
    ) -> None:
        """Start heartbeat for a WebSocket connection

        Args:
            websocket: WebSocket connection
            topic: Topic for logging
            interval: Seconds between pings
            timeout: Seconds to wait for pong response
        """
        try:
            while True:
                await asyncio.sleep(interval)

                # Send ping
                ping_message = {
                    "type": "ping",
                    "timestamp": datetime.utcnow().isoformat(),
                }

                try:
                    await websocket.send_json(ping_message)
                except Exception as e:
                    logger.debug(
                        "websocket_ping_failed",
                        topic=topic,
                        error=str(e),
                    )
                    break

        except asyncio.CancelledError:
            logger.debug("websocket_heartbeat_cancelled", topic=topic)

    @staticmethod
    async def handle_heartbeat_timeout(
        websocket: WebSocket,
        topic: str,
        timeout: int = 30,
    ) -> None:
        """Monitor for heartbeat timeout and close connection if no activity

        Args:
            websocket: WebSocket connection
            topic: Topic for logging
            timeout: Seconds before timeout
        """
        # TODO: Implement heartbeat monitoring
        pass


class MessageFilter:
    """Filters WebSocket messages based on criteria"""

    @staticmethod
    def filter_by_app_id(message: dict, app_id: int) -> bool:
        """Check if message is for a specific app

        Args:
            message: WebSocket message
            app_id: App ID to filter by

        Returns:
            True if message is for the app, False otherwise
        """
        return message.get("app_id") == app_id

    @staticmethod
    def filter_by_type(message: dict, message_type: str) -> bool:
        """Check if message is of a specific type

        Args:
            message: WebSocket message
            message_type: Message type to filter by

        Returns:
            True if message is of the type, False otherwise
        """
        return message.get("type") == message_type

    @staticmethod
    def filter_by_level(message: dict, level: str) -> bool:
        """Check if message has minimum log level

        Args:
            message: WebSocket message
            level: Minimum log level (debug, info, warning, error)

        Returns:
            True if message meets minimum level, False otherwise
        """
        levels = {"debug": 0, "info": 1, "warning": 2, "error": 3}
        message_level = levels.get(message.get("level", "info"), 1)
        filter_level = levels.get(level, 1)
        return message_level >= filter_level
