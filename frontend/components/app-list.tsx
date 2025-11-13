"use client";

import { useEffect, useState } from "react";
import { appsAPI } from "@/lib/api-client";

interface App {
  id: number;
  name: string;
  domain: string;
  status: string;
  created_at: string;
}

export function AppList() {
  const [apps, setApps] = useState<App[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    fetchApps();
  }, []);

  const fetchApps = async () => {
    try {
      setLoading(true);
      const data = await appsAPI.list();
      setApps(Array.isArray(data) ? data : []);
    } catch (err: any) {
      setError(err.message || "Failed to load apps");
    } finally {
      setLoading(false);
    }
  };

  const statusColor = (status: string) => {
    switch (status) {
      case "running":
        return "bg-green-100 text-green-800";
      case "stopped":
        return "bg-gray-100 text-gray-800";
      case "failed":
        return "bg-red-100 text-red-800";
      case "pending":
        return "bg-yellow-100 text-yellow-800";
      default:
        return "bg-gray-100 text-gray-800";
    }
  };

  if (loading) {
    return <div className="text-center py-8">Loading apps...</div>;
  }

  if (error) {
    return (
      <div className="p-4 bg-red-100 border border-red-400 text-red-700 rounded">
        {error}
      </div>
    );
  }

  if (apps.length === 0) {
    return (
      <div className="text-center py-8 text-gray-500">
        <p>No apps yet. Create your first app to get started!</p>
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      {apps.map((app) => (
        <div key={app.id} className="p-4 bg-white border border-gray-200 rounded-lg shadow-sm hover:shadow-md transition">
          <div className="flex justify-between items-start mb-3">
            <div>
              <h3 className="text-lg font-semibold">{app.name}</h3>
              <p className="text-sm text-gray-600">{app.domain || "No domain"}</p>
            </div>
            <span className={`px-2 py-1 text-xs font-medium rounded ${statusColor(app.status)}`}>
              {app.status}
            </span>
          </div>
          <p className="text-xs text-gray-500 mb-3">
            Created: {new Date(app.created_at).toLocaleDateString()}
          </p>
          <div className="flex gap-2">
            <button className="flex-1 px-3 py-2 text-sm bg-blue-600 text-white rounded hover:bg-blue-700">
              Manage
            </button>
            <button className="flex-1 px-3 py-2 text-sm border border-gray-300 rounded hover:bg-gray-50">
              Open
            </button>
          </div>
        </div>
      ))}
    </div>
  );
}
