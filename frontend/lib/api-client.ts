import { useAuthStore } from "./store";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

class APIClient {
  private baseUrl: string;

  constructor(baseUrl: string) {
    this.baseUrl = baseUrl;
  }

  private getHeaders(): Record<string, string> {
    const headers: Record<string, string> = {
      "Content-Type": "application/json",
    };

    const token = useAuthStore.getState().token;
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }

    return headers;
  }

  async request<T>(
    endpoint: string,
    method: string = "GET",
    body?: any
  ): Promise<T> {
    const url = `${this.baseUrl}${endpoint}`;
    const options: RequestInit = {
      method,
      headers: this.getHeaders(),
    };

    if (body) {
      options.body = JSON.stringify(body);
    }

    const response = await fetch(url, options);

    if (response.status === 401) {
      useAuthStore.getState().logout();
      throw new Error("Unauthorized");
    }

    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      throw new Error(error.message || `HTTP ${response.status}`);
    }

    return response.json();
  }

  get<T>(endpoint: string): Promise<T> {
    return this.request<T>(endpoint, "GET");
  }

  post<T>(endpoint: string, body: any): Promise<T> {
    return this.request<T>(endpoint, "POST", body);
  }

  put<T>(endpoint: string, body: any): Promise<T> {
    return this.request<T>(endpoint, "PUT", body);
  }

  delete<T>(endpoint: string): Promise<T> {
    return this.request<T>(endpoint, "DELETE");
  }
}

export const apiClient = new APIClient(API_BASE_URL);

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
};
