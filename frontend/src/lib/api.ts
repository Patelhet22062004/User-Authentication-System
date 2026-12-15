export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

const AUTH_ROUTES = ["/api/auth/login", "/api/auth/register", "/api/auth/refresh", "/api/auth/logout"];

export async function apiFetch<T>(path: string, options: RequestInit = {}, retry = true): Promise<T> {
  const res = await fetch(path, {
    ...options,
    headers: { "Content-Type": "application/json" },
    credentials: "include",
  });

  if (res.status === 401 && retry && !AUTH_ROUTES.includes(path)) {
    const refreshRes = await fetch("/api/auth/refresh", { method: "POST", credentials: "include" });
    if (refreshRes.ok) {
      return apiFetch<T>(path, options, false);
    }
  }

  const data = await res.json().catch(() => null);

  if (!res.ok) {
    throw new ApiError(res.status, data?.error?.message ?? "Something went wrong");
  }

  return data as T;
}
