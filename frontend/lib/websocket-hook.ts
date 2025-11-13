/**
 * WebSocket hook for React components - manages connection and message handling
 */
import { useEffect, useRef, useCallback, useState } from 'react';

export type WebSocketMessage = {
  type: string;
  [key: string]: any;
};

export type WebSocketStatus = 'connecting' | 'connected' | 'disconnected' | 'error';

interface UseWebSocketOptions {
  reconnect?: boolean;
  reconnectInterval?: number;
  maxReconnectAttempts?: number;
  heartbeatInterval?: number;
  onConnect?: () => void;
  onDisconnect?: () => void;
  onError?: (error: Event | Error) => void;
}

export function useWebSocket(
  url: string,
  onMessage: (data: WebSocketMessage) => void,
  options: UseWebSocketOptions = {},
) {
  const {
    reconnect = true,
    reconnectInterval = 3000,
    maxReconnectAttempts = 5,
    heartbeatInterval = 30000,
    onConnect,
    onDisconnect,
    onError,
  } = options;

  const wsRef = useRef<WebSocket | null>(null);
  const reconnectAttemptRef = useRef<number>(0);
  const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null);
  const heartbeatTimeoutRef = useRef<NodeJS.Timeout | null>(null);
  const [status, setStatus] = useState<WebSocketStatus>('disconnected');

  // Construct full WebSocket URL
  const getWebSocketUrl = useCallback(() => {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const host = window.location.host;
    return `${protocol}//${host}/api/v1${url}`;
  }, [url]);

  // Connect to WebSocket
  const connect = useCallback(() => {
    try {
      const wsUrl = getWebSocketUrl();
      console.log(`[WebSocket] Connecting to ${wsUrl}`);

      setStatus('connecting');
      wsRef.current = new WebSocket(wsUrl);

      wsRef.current.onopen = () => {
        console.log(`[WebSocket] Connected to ${url}`);
        setStatus('connected');
        reconnectAttemptRef.current = 0;

        if (onConnect) {
          onConnect();
        }

        // Start heartbeat
        startHeartbeat();
      };

      wsRef.current.onmessage = (event: MessageEvent) => {
        try {
          const data = JSON.parse(event.data);

          // Handle pong responses
          if (data.type === 'pong') {
            resetHeartbeat();
            return;
          }

          // Call message handler
          onMessage(data);
        } catch (error) {
          console.error('[WebSocket] Failed to parse message:', error);
        }
      };

      wsRef.current.onerror = (event: Event) => {
        console.error(`[WebSocket] Error on ${url}:`, event);
        setStatus('error');

        if (onError) {
          onError(event);
        }
      };

      wsRef.current.onclose = () => {
        console.log(`[WebSocket] Disconnected from ${url}`);
        setStatus('disconnected');
        stopHeartbeat();

        if (onDisconnect) {
          onDisconnect();
        }

        // Attempt reconnection
        if (reconnect && reconnectAttemptRef.current < maxReconnectAttempts) {
          reconnectAttemptRef.current += 1;
          console.log(
            `[WebSocket] Reconnecting in ${reconnectInterval}ms (attempt ${reconnectAttemptRef.current}/${maxReconnectAttempts})`
          );

          reconnectTimeoutRef.current = setTimeout(connect, reconnectInterval);
        }
      };
    } catch (error) {
      console.error('[WebSocket] Connection error:', error);
      setStatus('error');

      if (onError && error instanceof Error) {
        onError(error);
      }
    }
  }, [url, getWebSocketUrl, onMessage, onConnect, onDisconnect, onError, reconnect, reconnectInterval, maxReconnectAttempts]);

  // Start heartbeat monitoring
  const startHeartbeat = useCallback(() => {
    stopHeartbeat();

    heartbeatTimeoutRef.current = setTimeout(() => {
      if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
        console.log('[WebSocket] Sending ping');

        try {
          wsRef.current.send(
            JSON.stringify({
              type: 'ping',
              timestamp: new Date().toISOString(),
            })
          );

          // Set timeout for pong response
          const pongTimeout = setTimeout(() => {
            console.warn('[WebSocket] No pong response, closing connection');
            wsRef.current?.close();
          }, 5000);

          // Store timeout so we can clear it on pong
          (wsRef.current as any).pongTimeout = pongTimeout;
        } catch (error) {
          console.error('[WebSocket] Failed to send ping:', error);
        }
      }

      startHeartbeat();
    }, heartbeatInterval);
  }, [heartbeatInterval]);

  // Reset heartbeat (called when pong received)
  const resetHeartbeat = useCallback(() => {
    if ((wsRef.current as any)?.pongTimeout) {
      clearTimeout((wsRef.current as any).pongTimeout);
      (wsRef.current as any).pongTimeout = null;
    }
  }, []);

  // Stop heartbeat monitoring
  const stopHeartbeat = useCallback(() => {
    if (heartbeatTimeoutRef.current) {
      clearTimeout(heartbeatTimeoutRef.current);
      heartbeatTimeoutRef.current = null;
    }

    if ((wsRef.current as any)?.pongTimeout) {
      clearTimeout((wsRef.current as any).pongTimeout);
      (wsRef.current as any).pongTimeout = null;
    }
  }, []);

  // Send message to server
  const sendMessage = useCallback((message: WebSocketMessage) => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      try {
        wsRef.current.send(JSON.stringify(message));
      } catch (error) {
        console.error('[WebSocket] Failed to send message:', error);
      }
    } else {
      console.warn('[WebSocket] Cannot send message - connection not open');
    }
  }, []);

  // Disconnect
  const disconnect = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
      reconnectTimeoutRef.current = null;
    }

    stopHeartbeat();

    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }

    setStatus('disconnected');
  }, [stopHeartbeat]);

  // Effect: Connect on mount, cleanup on unmount
  useEffect(() => {
    connect();

    return () => {
      disconnect();
    };
  }, [url]); // Only re-run if URL changes

  return {
    status,
    sendMessage,
    disconnect,
    reconnect: connect,
    ws: wsRef.current,
  };
}
