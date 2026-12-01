/**
 * Client for the Platform Admin API (/api/v1/platform). Completely separate from the tenant client:
 *  - its own bearer token, kept in memory only (a reload means signing in again; no refresh cookie);
 *  - never sends a tenant header (platform routes do not resolve a tenant);
 *  - a 401 clears the platform session.
 */
import { ApiError, type Meta, type Query } from "@/lib/api";

const BASE = `${import.meta.env.VITE_API_URL || "/api/v1"}/platform`;

interface Hooks {
  getToken: () => string | null;
  onUnauthorized: () => void;
}
let hooks: Hooks = { getToken: () => null, onUnauthorized: () => {} };
export function configurePlatformApi(next: Hooks) {
  hooks = next;
}

function buildUrl(path: string, params?: Query) {
  const url = new URL(`${BASE}${path}`, window.location.origin);
  if (params) {
    for (const [key, value] of Object.entries(params)) {
      if (value !== undefined && value !== null && value !== "") url.searchParams.set(key, String(value));
    }
  }
  return url.pathname + url.search;
}

export async function platformRequest<T>(
  path: string,
  opts: { method?: "GET" | "POST" | "PATCH" | "PUT"; body?: unknown; params?: Query; auth?: boolean } = {},
): Promise<{ data: T; meta: Meta }> {
  const { method = "GET", body, params, auth = true } = opts;
  const token = hooks.getToken();
  const response = await fetch(buildUrl(path, params), {
    method,
    headers: {
      Accept: "application/json",
      ...(body !== undefined ? { "Content-Type": "application/json" } : {}),
      ...(auth && token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  let payload: any = null;
  try {
    payload = await response.json();
  } catch {
    /* non-JSON error page */
  }
  if (!response.ok) {
    if (response.status === 401 && auth) hooks.onUnauthorized();
    const err = payload?.error;
    throw new ApiError(
      response.status,
      err?.code ?? "HTTP_ERROR",
      err?.message ?? `Request failed (${response.status})`,
      err?.details ?? [],
      err?.correlationId,
    );
  }
  return { data: payload?.data as T, meta: payload?.meta ?? {} };
}

export const platformApi = {
  get: <T>(path: string, params?: Query) => platformRequest<T>(path, { params }),
  post: <T>(path: string, body?: unknown) => platformRequest<T>(path, { method: "POST", body: body ?? {} }),
  patch: <T>(path: string, body: unknown) => platformRequest<T>(path, { method: "PATCH", body }),
  put: <T>(path: string, body: unknown) => platformRequest<T>(path, { method: "PUT", body }),
};
