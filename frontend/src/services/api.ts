import type { Conflict, GraphResponse, Health, Memory, Project, RecallResponse } from "../types/api";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...options.headers },
    ...options
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({ detail: response.statusText }));
    throw new Error(body.detail ?? "Request failed");
  }
  return response.json() as Promise<T>;
}

export const api = {
  health: () => request<Health>("/api/health"),
  projects: () => request<Project[]>("/api/projects"),
  createProject: (name: string) => request<Project>("/api/projects", { method: "POST", body: JSON.stringify({ name }) }),
  memories: (status?: string, q?: string) => {
    const params = new URLSearchParams();
    if (status) params.set("status", status);
    if (q) params.set("q", q);
    const suffix = params.toString() ? `?${params.toString()}` : "";
    return request<Memory[]>(`/api/memories${suffix}`);
  },
  createMemory: (payload: {
    project_id?: string;
    project_name?: string;
    content: string;
    agent_name: string;
    session_id?: string;
    source?: string;
  }) => request<{ memory: Memory; conflicts: Conflict[] }>("/api/memories", { method: "POST", body: JSON.stringify(payload) }),
  forgetMemory: (id: string) => request<Record<string, unknown>>(`/api/memories/${id}`, { method: "DELETE" }),
  conflicts: () => request<Conflict[]>("/api/conflicts"),
  decide: (id: string, action: "accept-new" | "keep-old" | "merge" | "dismiss", reason: string, merged_content?: string) =>
    request<Record<string, unknown>>(`/api/conflicts/${id}/${action}`, {
      method: "POST",
      body: JSON.stringify({ reason, merged_content })
    }),
  recall: (payload: { project_id?: string; project_name?: string; query: string; session_id?: string }) =>
    request<RecallResponse>("/api/recall", { method: "POST", body: JSON.stringify(payload) }),
  graph: () => request<GraphResponse>("/api/graph"),
  audit: () => request<Record<string, unknown>[]>("/api/audit-events"),
  resetDemo: () => request<Record<string, unknown>>("/api/demo/reset", { method: "POST" }),
  seedDemo: () => request<Record<string, unknown>>("/api/demo/seed", { method: "POST" })
};

