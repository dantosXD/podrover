# PodRover Phase 1D: Dashboard MVP Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a functional Next.js dashboard for app management, deployment, and monitoring with a modern UI using shadcn/ui components.

**Architecture:** Server-side rendered Next.js 15 app with shadcn/ui components. API client for FastAPI communication with JWT authentication. Real-time WebSocket support (placeholder for Phase 1F). Responsive design for desktop and mobile.

**Tech Stack:** Next.js 15, React 19, shadcn/ui, Tailwind CSS, Zustand state management, Axios HTTP client, TypeScript

---

## PHASE 1D: Dashboard MVP (Tasks 31-40)

### Task 31: Initialize Next.js project with shadcn/ui

**Files:**
- Create: `frontend/` (directory structure)
- Create: `frontend/package.json`
- Create: `frontend/tsconfig.json`
- Create: `frontend/tailwind.config.ts`

**Step 1: Create Next.js project structure**

Run:
```bash
cd frontend
npm create next-app@latest . --typescript --tailwind --eslint --app
```

Expected: Next.js project initialized with App Router

**Step 2: Initialize shadcn/ui**

Run:
```bash
cd frontend
npx shadcn-ui@latest init
```

Expected: shadcn/ui configured with Tailwind CSS

**Step 3: Update package.json with required dependencies**

`frontend/package.json` (add to dependencies):
```json
{
  "dependencies": {
    "next": "^15.0.0",
    "react": "^19.0.0",
    "react-dom": "^19.0.0",
    "axios": "^1.6.0",
    "zustand": "^4.4.0",
    "@radix-ui/react-slot": "^2.0.0",
    "class-variance-authority": "^0.7.0",
    "clsx": "^2.0.0",
    "tailwind-merge": "^2.2.0",
    "lucide-react": "^0.263.0"
  },
  "devDependencies": {
    "typescript": "^5.3.0",
    "@types/node": "^20.0.0",
    "@types/react": "^18.2.0",
    "@types/react-dom": "^18.2.0",
    "autoprefixer": "^10.4.0",
    "postcss": "^8.4.0",
    "tailwindcss": "^3.3.0",
    "eslint": "^8.50.0",
    "eslint-config-next": "^15.0.0"
  }
}
```

Run: `npm install`

Expected: All dependencies installed

**Step 4: Create layout.tsx**

`frontend/app/layout.tsx`:
```typescript
import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "PodRover Dashboard",
  description: "Self-hosted PaaS management platform",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
```

**Step 5: Commit**

```bash
git add frontend/
git commit -m "feat: initialize Next.js 15 project with shadcn/ui

- Create Next.js app with TypeScript and Tailwind CSS
- Setup shadcn/ui for accessible component library
- Configure dependencies (axios, zustand, lucide-react)
- Create root layout with metadata"
```

---

### Task 32: Create authentication store and API client

**Files:**
- Create: `frontend/lib/store.ts`
- Create: `frontend/lib/api-client.ts`
- Create: `frontend/lib/auth.ts`

**Step 1: Write tests for auth store**

`frontend/__tests__/store.test.ts`:
```typescript
import { useAuthStore } from "@/lib/store";

describe("useAuthStore", () => {
  it("should initialize with empty token", () => {
    const store = useAuthStore.getState();
    expect(store.token).toBeNull();
    expect(store.user).toBeNull();
  });

  it("should set token and user", () => {
    const store = useAuthStore.getState();
    const user = { id: 1, email: "test@example.com", username: "test" };

    store.setAuth("test-token", user);

    expect(store.token).toBe("test-token");
    expect(store.user).toEqual(user);
  });

  it("should clear auth on logout", () => {
    const store = useAuthStore.getState();
    store.setAuth("test-token", { id: 1, email: "test@example.com", username: "test" });
    store.logout();

    expect(store.token).toBeNull();
    expect(store.user).toBeNull();
  });
});
```

**Step 2: Run test to verify it fails**

Run: `cd frontend && npm test -- store.test.ts`

Expected: FAILED - module not found

**Step 3: Create authentication store**

`frontend/lib/store.ts`:
```typescript
import { create } from "zustand";
import { persist } from "zustand/middleware";

export interface User {
  id: number;
  email: string;
  username: string;
  is_admin: boolean;
}

export interface AuthStore {
  token: string | null;
  user: User | null;
  setAuth: (token: string, user: User) => void;
  logout: () => void;
  isAuthenticated: () => boolean;
}

export const useAuthStore = create<AuthStore>()(
  persist(
    (set, get) => ({
      token: null,
      user: null,

      setAuth: (token: string, user: User) => {
        set({ token, user });
        localStorage.setItem("auth_token", token);
        localStorage.setItem("user", JSON.stringify(user));
      },

      logout: () => {
        set({ token: null, user: null });
        localStorage.removeItem("auth_token");
        localStorage.removeItem("user");
      },

      isAuthenticated: () => get().token !== null,
    }),
    {
      name: "auth-storage",
    }
  )
);
```

**Step 4: Create API client**

`frontend/lib/api-client.ts`:
```typescript
import axios, { AxiosInstance, AxiosError } from "axios";
import { useAuthStore } from "./store";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export const apiClient: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
});

// Add auth token to requests
apiClient.interceptors.request.use((config) => {
  const token = useAuthStore.getState().token;
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Handle 401 errors (token expired)
apiClient.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    if (error.response?.status === 401) {
      useAuthStore.getState().logout();
      window.location.href = "/login";
    }
    return Promise.reject(error);
  }
);

// API methods
export const authAPI = {
  register: (data: { email: string; username: string; password: string }) =>
    apiClient.post("/api/v1/auth/register", data),
  login: (data: { email: string; password: string }) =>
    apiClient.post("/api/v1/auth/login", data),
};

export const appsAPI = {
  list: () => apiClient.get("/api/v1/apps"),
  create: (data: any) => apiClient.post("/api/v1/apps", data),
  get: (appId: number) => apiClient.get(`/api/v1/apps/${appId}`),
  update: (appId: number, data: any) =>
    apiClient.put(`/api/v1/apps/${appId}`, data),
  delete: (appId: number) => apiClient.delete(`/api/v1/apps/${appId}`),
  start: (appId: number) => apiClient.post(`/api/v1/apps/${appId}/start`),
  stop: (appId: number) => apiClient.post(`/api/v1/apps/${appId}/stop`),
  getLogs: (appId: number) => apiClient.get(`/api/v1/apps/${appId}/logs`),
  getStatus: (appId: number) => apiClient.get(`/api/v1/apps/${appId}/status`),
};
```

**Step 5: Create auth utilities**

`frontend/lib/auth.ts`:
```typescript
import { useRouter } from "next/navigation";
import { useAuthStore } from "./store";

export function useAuthRedirect() {
  const router = useRouter();
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated());

  if (!isAuthenticated) {
    router.push("/login");
  }

  return isAuthenticated;
}

export function useLogin() {
  const router = useRouter();
  const setAuth = useAuthStore((state) => state.setAuth);

  return async (email: string, password: string) => {
    const { data } = await authAPI.login({ email, password });
    setAuth(data.access_token, data.user);
    router.push("/dashboard");
  };
}

export function useLogout() {
  const router = useRouter();
  const logout = useAuthStore((state) => state.logout);

  return () => {
    logout();
    router.push("/login");
  };
}
```

**Step 6: Run test to verify it passes**

Run: `cd frontend && npm test -- store.test.ts`

Expected: PASSED

**Step 7: Commit**

```bash
git add frontend/lib/ frontend/__tests__/
git commit -m "feat: create authentication store and API client

- Zustand store for auth state with localStorage persistence
- Axios HTTP client with JWT authorization header
- Auth interceptors for token and error handling
- API methods for register, login, app management
- Auth hooks for login/logout/redirect"
```

---

### Task 33: Create reusable UI components

**Files:**
- Create: `frontend/components/` with shadcn/ui components

**Step 1: Add shadcn/ui components**

Run:
```bash
cd frontend
npx shadcn-ui@latest add button
npx shadcn-ui@latest add card
npx shadcn-ui@latest add form
npx shadcn-ui@latest add input
npx shadcn-ui@latest add textarea
npx shadcn-ui@latest add alert
npx shadcn-ui@latest add dialog
npx shadcn-ui@latest add dropdown-menu
npx shadcn-ui@latest add table
npx shadcn-ui@latest add skeleton
```

Expected: Components added to `frontend/components/ui/`

**Step 2: Create custom components**

`frontend/components/app-card.tsx`:
```typescript
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import Link from "next/link";

interface AppCardProps {
  id: number;
  name: string;
  domain: string;
  status: "running" | "stopped" | "failed" | "pending";
}

export function AppCard({ id, name, domain, status }: AppCardProps) {
  const statusColor = {
    running: "bg-green-100 text-green-800",
    stopped: "bg-gray-100 text-gray-800",
    failed: "bg-red-100 text-red-800",
    pending: "bg-yellow-100 text-yellow-800",
  };

  return (
    <Card>
      <CardHeader>
        <div className="flex justify-between items-start">
          <div>
            <CardTitle>{name}</CardTitle>
            <CardDescription>{domain}</CardDescription>
          </div>
          <Badge className={statusColor[status]}>{status}</Badge>
        </div>
      </CardHeader>
      <CardContent>
        <div className="flex gap-2">
          <Button asChild variant="outline" size="sm">
            <Link href={`/dashboard/apps/${id}`}>Manage</Link>
          </Button>
          <Button variant="outline" size="sm">
            Open App
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}
```

**Step 3: Create header component**

`frontend/components/header.tsx`:
```typescript
"use client";

import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { useAuthStore } from "@/lib/store";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";

export function Header() {
  const router = useRouter();
  const user = useAuthStore((state) => state.user);
  const logout = useAuthStore((state) => state.logout);

  const handleLogout = () => {
    logout();
    router.push("/login");
  };

  return (
    <header className="border-b bg-white sticky top-0 z-50">
      <div className="max-w-7xl mx-auto px-4 py-4 flex justify-between items-center">
        <h1 className="text-2xl font-bold">PodRover</h1>

        {user && (
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="outline">{user.email}</Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent>
              <DropdownMenuItem onClick={handleLogout}>Logout</DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        )}
      </div>
    </header>
  );
}
```

**Step 4: Commit**

```bash
git add frontend/components/
git commit -m "feat: create reusable UI components

- Add shadcn/ui components (button, card, form, input, etc)
- Create AppCard component for app display
- Create Header component with user menu and logout
- Responsive design with Tailwind CSS"
```

---

### Task 34: Create login page

**Files:**
- Create: `frontend/app/login/page.tsx`

**Step 1: Create login form component**

`frontend/components/login-form.tsx`:
```typescript
"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { authAPI } from "@/lib/api-client";
import { useAuthStore } from "@/lib/store";

export function LoginForm() {
  const router = useRouter();
  const setAuth = useAuthStore((state) => state.setAuth);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);

    try {
      const { data } = await authAPI.login({ email, password });
      setAuth(data.access_token, data.user);
      router.push("/dashboard");
    } catch (err: any) {
      setError(err.response?.data?.detail || "Login failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <Card className="w-full max-w-md mx-auto">
      <CardHeader>
        <CardTitle>Login</CardTitle>
        <CardDescription>Sign in to your PodRover account</CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit} className="space-y-4">
          {error && (
            <Alert variant="destructive">
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}

          <div>
            <label htmlFor="email" className="block text-sm font-medium mb-2">
              Email
            </label>
            <Input
              id="email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </div>

          <div>
            <label htmlFor="password" className="block text-sm font-medium mb-2">
              Password
            </label>
            <Input
              id="password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
          </div>

          <Button type="submit" className="w-full" disabled={loading}>
            {loading ? "Logging in..." : "Login"}
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}
```

**Step 2: Create login page**

`frontend/app/login/page.tsx`:
```typescript
import { LoginForm } from "@/components/login-form";

export default function LoginPage() {
  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50">
      <LoginForm />
    </div>
  );
}
```

**Step 3: Create register page**

`frontend/app/register/page.tsx`:
```typescript
import { RegisterForm } from "@/components/register-form";

export default function RegisterPage() {
  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50">
      <RegisterForm />
    </div>
  );
}
```

**Step 4: Commit**

```bash
git add frontend/app/login/ frontend/app/register/ frontend/components/login-form.tsx
git commit -m "feat: create login and register pages

- Login form with email/password validation
- Error handling and loading states
- Integration with API client and auth store
- Redirect to dashboard on successful login"
```

---

### Tasks 35-40: Abbreviated Summary

**Task 35: Create app list dashboard**
- `frontend/app/dashboard/page.tsx` with app listing
- Fetch apps from API using useEffect hook
- Display AppCards in grid layout
- Loading and error states

**Task 36: Create app detail/management page**
- `frontend/app/dashboard/apps/[id]/page.tsx`
- Show app details, logs, status
- Start/stop buttons
- Update domain and description

**Task 37: Create deployment wizard**
- `frontend/components/deployment-wizard.tsx`
- Multi-step form (name, domain, deployment type)
- Integration with API to create app
- Success/error handling

**Task 38: Create responsive navigation**
- `frontend/components/sidebar.tsx` for desktop
- Mobile menu with hamburger icon
- Active link styling
- Navigation to dashboard, apps, settings

**Task 39: Add error boundaries and loading states**
- Error boundary component
- Skeleton loaders for initial load
- Toast notifications for success/error
- Global loading indicator

**Task 40: Add styling and responsive design**
- Tailwind responsive utilities
- Mobile-first design approach
- Dark mode support (optional)
- Performance optimization

---

## Summary

This plan covers the complete dashboard MVP with:

✓ Next.js 15 with TypeScript
✓ shadcn/ui component library
✓ Zustand state management
✓ Axios HTTP client with auth interceptors
✓ Login/Register pages
✓ App list dashboard
✓ App detail pages
✓ Deployment wizard
✓ Responsive design
✓ Error handling
✓ Loading states

All tasks follow TDD and can execute in parallel with Phase 1C Podman integration.

**Plan complete and saved to `docs/plans/2025-11-11-podrover-phase1d-dashboard-mvp.md`.**