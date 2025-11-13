'use client';

import { useEffect, useState } from 'react';
import { DeploymentLogs } from './deployment-logs';
import { MetricsDisplay } from './metrics-display';

interface DeploymentStatusProps {
  appId: number;
  appName?: string;
}

export function DeploymentStatus({
  appId,
  appName = 'App',
}: DeploymentStatusProps) {
  const [deploymentStatus, setDeploymentStatus] = useState<string>('unknown');
  const [progress, setProgress] = useState<number>(0);
  const [showMetrics, setShowMetrics] = useState<boolean>(false);

  useEffect(() => {
    // This would be connected to WebSocket messages in a real implementation
    // For now, showing the structure
  }, []);

  return (
    <div className="space-y-6">
      {/* Header with Status */}
      <div className="bg-white rounded-lg border border-gray-200 p-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-2xl font-bold text-gray-900">{appName}</h2>
          <div className="flex items-center gap-3">
            <div className="text-right">
              <p className="text-sm text-gray-600">Deployment Status</p>
              <p className="text-lg font-semibold text-gray-900 capitalize">
                {deploymentStatus}
              </p>
            </div>
            <div
              className={`w-4 h-4 rounded-full ${
                deploymentStatus === 'running'
                  ? 'bg-green-500'
                  : deploymentStatus === 'deploying'
                  ? 'bg-yellow-500'
                  : deploymentStatus === 'failed'
                  ? 'bg-red-500'
                  : 'bg-gray-500'
              }`}
            />
          </div>
        </div>

        {/* Progress Bar */}
        {['deploying', 'queued', 'in_progress'].includes(deploymentStatus) && (
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-sm font-medium text-gray-700">
                Deployment Progress
              </span>
              <span className="text-sm text-gray-600">{progress}%</span>
            </div>
            <div className="w-full bg-gray-200 rounded-full h-2">
              <div
                className="bg-blue-500 h-2 rounded-full transition-all duration-300"
                style={{ width: `${progress}%` }}
              />
            </div>
          </div>
        )}
      </div>

      {/* Tabs for Logs and Metrics */}
      <div>
        <div className="border-b border-gray-200 mb-4">
          <div className="flex gap-4">
            <button
              onClick={() => setShowMetrics(false)}
              className={`py-2 px-4 border-b-2 font-medium text-sm transition-colors ${
                !showMetrics
                  ? 'border-blue-500 text-blue-600'
                  : 'border-transparent text-gray-600 hover:text-gray-900'
              }`}
            >
              Deployment Logs
            </button>
            <button
              onClick={() => setShowMetrics(true)}
              className={`py-2 px-4 border-b-2 font-medium text-sm transition-colors ${
                showMetrics
                  ? 'border-blue-500 text-blue-600'
                  : 'border-transparent text-gray-600 hover:text-gray-900'
              }`}
            >
              Metrics
            </button>
          </div>
        </div>

        {/* Content */}
        <div className="min-h-96">
          {!showMetrics ? (
            <DeploymentLogs appId={appId} />
          ) : (
            <MetricsDisplay appId={appId} />
          )}
        </div>
      </div>

      {/* Quick Actions */}
      <div className="flex gap-2">
        <button className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors text-sm font-medium">
          Restart Deployment
        </button>
        <button className="px-4 py-2 bg-gray-200 text-gray-900 rounded-lg hover:bg-gray-300 transition-colors text-sm font-medium">
          View Logs
        </button>
      </div>
    </div>
  );
}
