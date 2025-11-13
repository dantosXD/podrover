"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { Header } from "@/components/header";
import { AppList } from "@/components/app-list";
import { useAuthStore } from "@/lib/store";

export default function DashboardPage() {
  const router = useRouter();
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated());

  useEffect(() => {
    if (!isAuthenticated) {
      router.push("/login");
    }
  }, [isAuthenticated, router]);

  if (!isAuthenticated) {
    return null;
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Header />
      <main className="max-w-7xl mx-auto px-4 py-8">
        <div className="flex justify-between items-center mb-8">
          <div>
            <h2 className="text-3xl font-bold">My Apps</h2>
            <p className="text-gray-600">Manage and deploy your applications</p>
          </div>
          <button className="px-4 py-2 bg-blue-600 text-white rounded-md font-medium hover:bg-blue-700">
            New App
          </button>
        </div>
        <AppList />
      </main>
    </div>
  );
}
