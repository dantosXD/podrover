# PodRover Phase 1F: Real-Time Features Implementation Plan (Outline)

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Enable real-time updates for deployment logs, metrics, and app status via WebSocket streaming and server-sent events.

**Architecture:** WebSocket endpoints for live data. Server-sent events for metrics. Connection management with reconnect logic. Client-side listeners and UI updates. Real-time notifications.

**Tech Stack:** FastAPI WebSocket, Redis pub/sub for message broadcasting, Client-side WebSocket API, React hooks for real-time state

---

## PHASE 1F: Real-Time Features (Tasks 51-60)

### Tasks 51-55: WebSocket Infrastructure
- Task 51: FastAPI WebSocket endpoint setup
- Task 52: Connection manager for WebSocket clients
- Task 53: Message types and schemas for real-time data
- Task 54: Connection persistence and reconnection logic
- Task 55: Broadcasting to multiple subscribers

### Tasks 56-60: Real-Time Data Streams
- Task 56: Deployment progress streaming
- Task 57: Container logs streaming
- Task 58: Metrics aggregation and streaming
- Task 59: Frontend WebSocket integration
- Task 60: UI updates from real-time events

---

## Core Implementation Patterns

### WebSocket Endpoint Pattern (FastAPI)

```python
from fastapi import WebSocket, WebSocketDisconnect
import json

@app.websocket("/ws/deployments/{app_id}")
async def websocket_deployments(websocket: WebSocket, app_id: int):
    """WebSocket endpoint for deployment logs and status"""
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_text()
            # Process incoming message if needed

            # Send deployment updates
            await websocket.send_json({
                "type": "deployment_status",
                "status": "running",
                "progress": 45,
                "timestamp": datetime.utcnow().isoformat()
            })
    except WebSocketDisconnect:
        logger.info(f"Client disconnected from deployment {app_id}")
```

### Frontend WebSocket Hook (React)

```typescript
import { useEffect, useRef } from "react";

export function useWebSocket(url: string, onMessage: (data: any) => void) {
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const wsUrl = `${protocol}//${window.location.host}${url}`;

    wsRef.current = new WebSocket(wsUrl);

    wsRef.current.onmessage = (event) => {
      onMessage(JSON.parse(event.data));
    };

    wsRef.current.onerror = (error) => {
      logger.error("WebSocket error", error);
    };

    return () => {
      wsRef.current?.close();
    };
  }, [url, onMessage]);

  return wsRef.current;
}
```

---

## Message Types

### Deployment Status
```json
{
  "type": "deployment_status",
  "status": "deploying",
  "progress": 50,
  "app_id": 1,
  "timestamp": "2025-11-11T20:30:00Z"
}
```

### Deployment Log
```json
{
  "type": "deployment_log",
  "level": "info",
  "message": "Deploying container...",
  "app_id": 1,
  "timestamp": "2025-11-11T20:30:00Z"
}
```

### Metrics Update
```json
{
  "type": "metrics",
  "app_id": 1,
  "cpu_usage": 25.5,
  "memory_usage": 512,
  "memory_total": 2048,
  "disk_usage": 1024,
  "disk_total": 10240,
  "network_in": 1024000,
  "network_out": 512000,
  "timestamp": "2025-11-11T20:30:00Z"
}
```

---

## Expected Outcomes

✓ Real-time deployment log streaming
✓ Live metrics (CPU, memory, disk, network)
✓ Instant app status updates
✓ Connection recovery on disconnect
✓ Multiple concurrent WebSocket connections
✓ Scalable with Redis pub/sub
✓ Frontend UI updates automatically
✓ Zero polling, pure push-based updates

---

## Integration Points

**Phase 1A-1B:** Build on authentication, ensure WebSocket requires auth
**Phase 1C:** Emit events from Podman service (container started, stopped, etc)
**Phase 1D:** Frontend listens to WebSocket, updates UI in real-time
**Phase 1E:** Build logs streamed via WebSocket

---

## Advanced Features (Post-MVP)

- Rate limiting WebSocket messages
- Message compression for large payloads
- Client-side filtering of messages
- Replay of recent messages on connect
- Redis clustering for multi-node deployments
- Health checks for stale connections

---

## Testing Strategy

**Unit Tests:**
- Message serialization
- Connection manager logic
- Event broadcasting

**Integration Tests:**
- Multiple clients connecting
- Message delivery
- Reconnection handling

**Load Tests:**
- 100+ concurrent connections
- Message throughput
- Memory usage under load

---

This phase brings PodRover to feature parity with modern cloud platforms, providing enterprise-grade real-time monitoring and feedback.