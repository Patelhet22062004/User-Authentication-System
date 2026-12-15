import type { ApiErrorPayload } from "@/lib/types";

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

const SKIP_REFRESH = [
  "/api/auth/login",
  "/api/auth/register",
  "/api/auth/refresh",
  "/api/auth/logout",
];

export async function apiFetch<T>(
  path: string,
  init: RequestInit = {},
  allowRefresh = true,
): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(path, {
    ...init,
    headers,
    credentials: "include",
  });

  if (res.status === 401 && allowRefresh && !SKIP_REFRESH.includes(path)) {
    const refreshed = await fetch("/api/auth/refresh", {
      method: "POST",
      credentials: "include",
    });
    if (refreshed.ok) {
      return apiFetch<T>(path, init, false);
    }
  }

  if (!res.ok) {
    let message = res.statusText || "Request failed";
    let code = `HTTP_${res.status}`;
    try {
      const data = (await res.json()) as Partial<ApiErrorPayload>;
      if (data.error) {
        message = data.error.message || message;
        code = data.error.code || code;
      }
    } catch {
    }
    throw new ApiError(res.status, code, message);
  }

  return (await res.json()) as T;
}
