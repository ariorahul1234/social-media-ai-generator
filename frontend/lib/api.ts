import { getToken, setToken } from "./auth";
import type {
  Content,
  GenerationOptions,
  Health,
  HistoryItem,
  Job,
  Page,
  Platform,
  Result,
  Stats,
  TargetSpec,
  TokenResponse,
  Usage,
  User,
  UserSettings,
  Video,
  YouTubeFormat,
} from "./types";

export const API_BASE = (process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
    public details?: unknown,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

/** Convert any thrown value into a short user-facing message. */
export function errorMessage(err: unknown): string {
  if (err instanceof ApiError) {
    if (err.code === "validation_error" && Array.isArray(err.details) && err.details.length) {
      const first = err.details[0] as { field?: string; msg?: string; message?: string };
      return `${err.message} ${first.field ? `${first.field}: ` : ""}${first.message ?? first.msg ?? ""}`.trim();
    }
    return err.message;
  }
  if (err instanceof TypeError) return "Cannot reach the server. Is the backend running?";
  return "Something went wrong. Please try again.";
}

export async function parseError(res: Response): Promise<ApiError> {
  let code = "http_error";
  let message = `Request failed (${res.status}).`;
  let details: unknown;
  try {
    const body = await res.json();
    if (body?.error) {
      code = body.error.code ?? code;
      message = body.error.message ?? message;
      details = body.error.details;
    }
  } catch {
    /* non-JSON error body */
  }
  if (res.status === 401) setToken(null);
  return new ApiError(res.status, code, message, details);
}

const PUBLIC_PATHS = ["/api/v1/health", "/api/v1/platforms", "/api/v1/auth/login", "/api/v1/auth/register"];

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  const token = getToken();
  // Signed out: don't send requests that are certain to fail; pages redirect to /login.
  if (!token && !PUBLIC_PATHS.some((p) => path.startsWith(p))) {
    throw new ApiError(401, "unauthorized", "Please sign in.");
  }
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (init.body && !(init.body instanceof FormData)) headers.set("Content-Type", "application/json");
  const res = await fetch(`${API_BASE}${path}`, { ...init, headers });
  if (!res.ok) throw await parseError(res);
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

const json = (body: unknown) => JSON.stringify(body);

export const api = {
  health: () => request<Health>("/api/v1/health"),
  platforms: () => request<TargetSpec[]>("/api/v1/platforms"),

  register: (email: string, password: string) =>
    request<TokenResponse>("/api/v1/auth/register", { method: "POST", body: json({ email, password }) }),
  login: (email: string, password: string) =>
    request<TokenResponse>("/api/v1/auth/login", { method: "POST", body: json({ email, password }) }),
  me: () => request<User>("/api/v1/auth/me"),

  getVideo: (id: string) => request<Video>(`/api/v1/videos/${id}`),
  analyze: (id: string, options?: GenerationOptions) =>
    request<Job>(`/api/v1/videos/${id}/analyze`, { method: "POST", body: json(options ? { options } : {}) }),
  generate: (id: string, platforms: Platform[], youtube_formats: YouTubeFormat[]) =>
    request<Job>(`/api/v1/videos/${id}/generate`, { method: "POST", body: json({ platforms, youtube_formats }) }),
  getJob: (id: string) => request<Job>(`/api/v1/jobs/${id}`),
  results: (videoId: string) => request<Result[]>(`/api/v1/videos/${videoId}/results`),
  deleteVideo: (id: string) => request<void>(`/api/v1/videos/${id}`, { method: "DELETE" }),

  editResult: (id: string, fields: Content) =>
    request<Result>(`/api/v1/results/${id}`, { method: "PATCH", body: json({ fields }) }),
  revertResult: (id: string) => request<Result>(`/api/v1/results/${id}/revert`, { method: "POST" }),
  regenerate: (id: string, field?: string, instructions?: string) =>
    request<Result>(`/api/v1/results/${id}/regenerate`, {
      method: "POST",
      body: json({ field: field ?? null, instructions: instructions || null }),
    }),

  history: (page = 1, q = "") =>
    request<Page<HistoryItem>>(`/api/v1/history?page=${page}&page_size=20${q ? `&q=${encodeURIComponent(q)}` : ""}`),
  getSettings: () => request<UserSettings>("/api/v1/settings"),
  saveSettings: (s: UserSettings) => request<UserSettings>("/api/v1/settings", { method: "PUT", body: json(s) }),
  usage: () => request<Usage>("/api/v1/usage"),
  stats: (days = 14) => request<Stats>(`/api/v1/stats?days=${days}`),

  /** Fetch an authorized binary (thumbnail/frame/export) as a Blob. */
  blob: async (path: string): Promise<Blob> => {
    const token = getToken();
    const res = await fetch(`${API_BASE}${path}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) throw await parseError(res);
    return res.blob();
  },
};

export interface UploadInput {
  file: File;
  options: GenerationOptions;
}

/**
 * Upload with progress reporting (fetch() cannot report upload progress, so XHR is used).
 */
export function uploadVideo(
  { file, options }: UploadInput,
  onProgress: (fraction: number) => void,
): { promise: Promise<Video>; abort: () => void } {
  const xhr = new XMLHttpRequest();
  const promise = new Promise<Video>((resolve, reject) => {
    const form = new FormData();
    form.append("file", file);
    if (options.topic) form.append("topic", options.topic);
    if (options.audience) form.append("audience", options.audience);
    form.append("language", options.language || "auto");
    if (options.tone) form.append("tone", options.tone);
    if (options.context) form.append("context", options.context);
    form.append("platforms", options.platforms.join(","));
    form.append("youtube_formats", options.youtube_formats.join(","));

    xhr.open("POST", `${API_BASE}/api/v1/videos`);
    const token = getToken();
    if (token) xhr.setRequestHeader("Authorization", `Bearer ${token}`);
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable) onProgress(e.loaded / e.total);
    };
    xhr.onload = async () => {
      const res = new Response(xhr.responseText, { status: xhr.status });
      if (xhr.status >= 200 && xhr.status < 300) resolve(JSON.parse(xhr.responseText) as Video);
      else reject(await parseError(res));
    };
    xhr.onerror = () => reject(new TypeError("Network error"));
    xhr.onabort = () => reject(new ApiError(0, "aborted", "Upload cancelled."));
    xhr.send(form);
  });
  return { promise, abort: () => xhr.abort() };
}

export async function downloadExport(videoId: string, format: "markdown" | "json", filename: string) {
  const blob = await api.blob(`/api/v1/videos/${videoId}/export?format=${format}`);
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}
