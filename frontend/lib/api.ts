export const APP_BASE = "/storyteller";

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

function resolveUrl(path: string): string {
  if (
    path.startsWith("/api/") ||
    path.startsWith("/media/") ||
    path.startsWith("/ws/")
  ) {
    return `${APP_BASE}${path}`;
  }
  return path;
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const url = resolveUrl(path);
  const response = await fetch(url, {
    ...init,
    headers,
    credentials: "include",
  });
  if (response.status === 401 && path !== "/api/auth/login") {
    if (
      typeof window !== "undefined" &&
      window.location.pathname !== `${APP_BASE}/login`
    ) {
      window.location.assign(`${APP_BASE}/login`);
    }
    throw new ApiError("Not authenticated", 401);
  }
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const data = (await response.json()) as { detail?: string };
      if (data.detail) {
        detail = data.detail;
      }
    } catch {
      // keep fallback
    }
    throw new ApiError(detail, response.status);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}
