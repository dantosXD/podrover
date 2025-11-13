'use client';

import { useEffect, useState } from 'react';
import { useWebSocket, WebSocketMessage } from '@/lib/websocket-hook';

export interface Metrics {
  type: string;
  app_id: number;
  cpu_usage: number;
  memory_usage: number;
  memory_total: number;
  disk_usage: number;
  disk_total: number;
  network_in: number;
  network_out: number;
  timestamp: string;
}

interface MetricsDisplayProps {
  appId: number;
}

function MetricCard({
  label,
  value,
  unit,
  max,
  color = 'blue',
}: {
  label: string;
  value: number;
  unit: string;
  max?: number;
  color?: string;
}) {
  const percentage = max ? (value / max) * 100 : value;
  const colorClass = {
    blue: 'bg-blue-500',
    green: 'bg-green-500',
    yellow: 'bg-yellow-500',
    red: 'bg-red-500',
  }[color];

  const textColor = {
    blue: 'text-blue-600',
    green: 'text-green-600',
    yellow: 'text-yellow-600',
    red: 'text-red-600',
  }[color];

  return (
    <div className="bg-white rounded-lg border border-gray-200 p-4">
      <div className="flex items-center justify-between mb-2">
        <h4 className="text-sm font-medium text-gray-900">{label}</h4>
        <span className={`text-lg font-semibold ${textColor}`}>
          {value.toFixed(1)}{unit}
        </span>
      </div>
      {max && (
        <>
          <div className="w-full bg-gray-200 rounded-full h-2">
            <div
              className={`${colorClass} h-2 rounded-full transition-all duration-300`}
              style={{ width: `${Math.min(percentage, 100)}%` }}
            />
          </div>
          <div className="text-xs text-gray-500 mt-1">
            {((percentage / 100) * max).toFixed(0)} / {max.toFixed(0)} MB
          </div>
        </>
      )}
    </div>
  );
}

export function MetricsDisplay({ appId }: MetricsDisplayProps) {
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [wsStatus, setWsStatus] = useState<string>('disconnected');

  const handleMessage = (message: WebSocketMessage) => {
    if (message.type === 'metrics' && message.app_id === appId) {
      setMetrics(message as Metrics);
    }
  };

  useWebSocket(`/ws/metrics/${appId}`, handleMessage, {
    reconnect: true,
    reconnectInterval: 3000,
    maxReconnectAttempts: 10,
  });

  if (!metrics) {
    return (
      <div className="bg-gray-50 rounded-lg border border-gray-200 p-8 text-center text-gray-500">
        Waiting for metrics data...
      </div>
    );
  }

  const getStatusColor = (percentage: number) => {
    if (percentage < 50) return 'green';
    if (percentage < 80) return 'yellow';
    return 'red';
  };

  const cpuColor = getStatusColor(metrics.cpu_usage);
  const memoryPercentage = (metrics.memory_usage / metrics.memory_total) * 100;
  const memoryColor = getStatusColor(memoryPercentage);
  const diskPercentage = (metrics.disk_usage / metrics.disk_total) * 100;
  const diskColor = getStatusColor(diskPercentage);

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-semibold text-gray-900">Container Metrics</h3>
        <div className="flex items-center gap-2">
          <span className="text-xs text-gray-600">Last updated:</span>
          <span className="text-xs font-medium text-gray-900">
            {new Date(metrics.timestamp).toLocaleTimeString()}
          </span>
        </div>
      </div>

      {/* Metrics Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <MetricCard
          label="CPU Usage"
          value={metrics.cpu_usage}
          unit="%"
          max={100}
          color={cpuColor}
        />
        <MetricCard
          label="Memory Usage"
          value={memoryPercentage}
          unit="%"
          max={100}
          color={memoryColor}
        />
        <MetricCard
          label="Disk Usage"
          value={diskPercentage}
          unit="%"
          max={100}
          color={diskColor}
        />
      </div>

      {/* Network Stats */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="bg-white rounded-lg border border-gray-200 p-4">
          <h4 className="text-sm font-medium text-gray-900 mb-2">Network In</h4>
          <p className="text-2xl font-semibold text-gray-900">
            {(metrics.network_in / 1024 / 1024).toFixed(2)} MB
          </p>
        </div>
        <div className="bg-white rounded-lg border border-gray-200 p-4">
          <h4 className="text-sm font-medium text-gray-900 mb-2">Network Out</h4>
          <p className="text-2xl font-semibold text-gray-900">
            {(metrics.network_out / 1024 / 1024).toFixed(2)} MB
          </p>
        </div>
      </div>
    </div>
  );
}
