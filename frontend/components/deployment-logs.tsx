'use client';

import { useEffect, useState, useRef } from 'react';
import { useWebSocket, WebSocketMessage } from '@/lib/websocket-hook';

export interface DeploymentLog {
  type: string;
  app_id: number;
  level: string;
  message: string;
  timestamp: string;
}

interface DeploymentLogsProps {
  appId: number;
  autoScroll?: boolean;
  maxLogs?: number;
}

export function DeploymentLogs({
  appId,
  autoScroll = true,
  maxLogs = 500,
}: DeploymentLogsProps) {
  const [logs, setLogs] = useState<DeploymentLog[]>([]);
  const [status, setStatus] = useState<string>('disconnected');
  const logsEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    if (autoScroll) {
      logsEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }
  };

  const handleMessage = (message: WebSocketMessage) => {
    // Handle deployment logs
    if (message.type === 'deployment_log' && message.app_id === appId) {
      setLogs((prev) => {
        const newLogs = [...prev, message as DeploymentLog];
        // Keep only last N logs
        return newLogs.slice(-maxLogs);
      });

      scrollToBottom();
    }

    // Handle deployment status
    if (message.type === 'deployment_status' && message.app_id === appId) {
      setStatus(message.status);
    }
  };

  const { status: wsStatus } = useWebSocket(
    `/ws/deployments/${appId}`,
    handleMessage,
    {
      reconnect: true,
      reconnectInterval: 3000,
      maxReconnectAttempts: 10,
    }
  );

  useEffect(() => {
    scrollToBottom();
  }, [logs]);

  const getLogColor = (level: string) => {
    switch (level) {
      case 'debug':
        return 'text-gray-500';
      case 'info':
        return 'text-blue-600';
      case 'warning':
        return 'text-yellow-600';
      case 'error':
        return 'text-red-600';
      default:
        return 'text-gray-700';
    }
  };

  return (
    <div className="flex flex-col h-full bg-gray-50 rounded-lg border border-gray-200">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-gray-200">
        <h3 className="text-sm font-semibold text-gray-900">Deployment Logs</h3>
        <div className="flex items-center gap-2">
          <span className="text-xs font-medium text-gray-600">
            {logs.length} logs
          </span>
          <div
            className={`w-2 h-2 rounded-full ${
              wsStatus === 'connected'
                ? 'bg-green-500'
                : wsStatus === 'connecting'
                ? 'bg-yellow-500'
                : 'bg-red-500'
            }`}
          />
          <span className="text-xs text-gray-600 capitalize">{wsStatus}</span>
        </div>
      </div>

      {/* Logs Container */}
      <div className="flex-1 overflow-y-auto p-4 font-mono text-sm bg-gray-900">
        {logs.length === 0 ? (
          <div className="text-center text-gray-500 py-8">
            Waiting for logs...
          </div>
        ) : (
          <div className="space-y-0">
            {logs.map((log, index) => (
              <div
                key={index}
                className={`${getLogColor(log.level)} whitespace-pre-wrap break-words`}
              >
                <span className="text-gray-600">[{log.timestamp}]</span>{' '}
                <span className="text-gray-400">[{log.level.toUpperCase()}]</span>{' '}
                {log.message}
              </div>
            ))}
            <div ref={logsEndRef} />
          </div>
        )}
      </div>

      {/* Status indicator */}
      <div className="px-4 py-2 border-t border-gray-200 bg-gray-50 text-xs text-gray-600">
        {status && <span>Status: {status}</span>}
      </div>
    </div>
  );
}
