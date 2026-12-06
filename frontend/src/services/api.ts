import {
  AppSettings,
  DashboardStats,
  GeneratedTask,
  ReferenceImplementation,
  Repository,
  TestSuite,
  ValidationReport,
} from "../types";

const BASE = "/api";

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${url}`, options);
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch {
      // ignore json parse error
    }
    throw new Error(detail);
  }
  return res.json();
}

export const api = {
  // Dashboard & Search
  getDashboardStats: () => request<DashboardStats>("/dashboard/stats"),
  globalSearch: (q: string) =>
    request<{
      repositories: Array<{ id: number; name: string; language: string | null }>;
      tasks: Array<{ id: number; task_code: string; title: string; status: string }>;
    }>(`/search?q=${encodeURIComponent(q)}`),

  // Repositories
  listRepositories: () => request<Repository[]>("/repositories"),
  getRepository: (id: number) => request<Repository>(`/repositories/${id}`),
  loadSampleRepository: () =>
    request<Repository>("/repositories/sample", { method: "POST" }),
  uploadRepository: (file: File, name: string, autoAnalyze = true) => {
    const form = new FormData();
    form.append("file", file);
    form.append("name", name);
    form.append("auto_analyze", String(autoAnalyze));
    return request<Repository>("/repositories/upload", {
      method: "POST",
      body: form,
    });
  },
  cloneRepository: (payload: { url: string; name?: string; branch?: string }) =>
    request<Repository>("/repositories/clone", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  analyzeRepository: (id: number) =>
    request<Repository>(`/repositories/${id}/analyze`, { method: "POST" }),
  getRepositoryAnalysis: (id: number) =>
    request<any>(`/repositories/${id}/analysis`),
  deleteRepository: (id: number) =>
    request<{ deleted: boolean; id: number }>(`/repositories/${id}`, {
      method: "DELETE",
    }),

  // Tasks
  generateTask: (payload: {
    repository_id: number;
    category: string;
    difficulty: string;
    feature_description?: string;
    target_module?: string;
    programming_language?: string;
    testing_requirements?: string;
    use_ai?: boolean;
  }) =>
    request<GeneratedTask>("/tasks/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  listTasks: (params?: Record<string, string>) => {
    const sp = new URLSearchParams();
    if (params) {
      Object.entries(params).forEach(([k, v]) => {
        if (v) sp.set(k, v);
      });
    }
    const qs = sp.toString();
    return request<GeneratedTask[]>(`/tasks${qs ? `?${qs}` : ""}`);
  },
  getTask: (id: number) => request<GeneratedTask>(`/tasks/${id}`),
  updateTask: (id: number, payload: Record<string, any>) =>
    request<GeneratedTask>(`/tasks/${id}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  regenerateTask: (id: number) =>
    request<GeneratedTask>(`/tasks/${id}/regenerate`, { method: "POST" }),
  deleteTask: (id: number) =>
    request<{ deleted: boolean; id: number }>(`/tasks/${id}`, {
      method: "DELETE",
    }),
  getTaskImplementation: (id: number) =>
    request<ReferenceImplementation>(`/tasks/${id}/implementation`),
  getTaskTests: (id: number) => request<TestSuite[]>(`/tasks/${id}/tests`),

  // Validation & Reports
  runValidation: (taskId: number) =>
    request<ValidationReport>(`/validation/${taskId}/run`, { method: "POST" }),
  getValidation: (taskId: number) => request<any>(`/validation/${taskId}`),
  listReports: () => request<any[]>("/reports"),
  getReportJson: (taskId: number) => request<any>(`/reports/${taskId}?format=json`),

  // Settings
  getSettings: () => request<AppSettings>("/settings"),
  updateSettings: (payload: Record<string, any>) =>
    request<AppSettings>("/settings", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
};
