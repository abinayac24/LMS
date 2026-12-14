/**
 * Central API client.
 *  - Base path /api/v1 (proxied to FastAPI in development, same origin in production).
 *  - Access token lives in memory only; the refresh token is an HttpOnly cookie.
 *  - One silent refresh (single-flight) on 401, then the request is retried once.
 *  - Never sends a tenant id: the tenant is resolved by the server from the host
 *    (development only: X-Tenant-Slug from VITE_DEV_TENANT_SLUG).
 */

export interface Meta {
  total?: number;
  page?: number;
  pageSize?: number;
}

export interface ErrorDetail {
  field?: string;
  message: string;
  type?: string;
}

export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
    public details: ErrorDetail[] = [],
    public correlationId?: string,
    /** Seconds the server asked us to wait (the Retry-After header of a 429). */
    public retryAfter?: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

const BASE = import.meta.env.VITE_API_URL || "/api/v1";
const DEV_TENANT = import.meta.env.DEV ? (import.meta.env.VITE_DEV_TENANT_SLUG as string | undefined) : undefined;
/** Development only: the invitation page names its institution (production resolves it from the host). */
let tenantOverride: string | undefined;
const TENANT_KEY = "lms.devTenant";
const SLUG_RE = /^[a-z0-9-]{1,63}$/;

/** Trim + lowercase; undefined when the text cannot be an institution code. */
export function normalizeTenantSlug(value: string | null | undefined): string | undefined {
  const slug = value?.trim().toLowerCase();
  return slug && SLUG_RE.test(slug) ? slug : undefined;
}
function storedTenant(): string | undefined {
  try {
    return normalizeTenantSlug(window.localStorage.getItem(TENANT_KEY));
  } catch {
    return undefined;
  }
}
/** Development only. Sets the institution for this page load; `persist` also remembers it in this browser. */
export function setTenantOverride(slug: string | undefined, persist = false) {
  if (!import.meta.env.DEV) {
    tenantOverride = undefined;
    return;
  }
  tenantOverride = normalizeTenantSlug(slug);
  if (!persist) return;
  try {
    if (tenantOverride) window.localStorage.setItem(TENANT_KEY, tenantOverride);
    else window.localStorage.removeItem(TENANT_KEY);
  } catch {
    /* storage blocked: the in-memory value still works for this page load */
  }
}
/** Forget the remembered institution (development only). */
export function clearStoredTenant() {
  tenantOverride = undefined;
  try {
    window.localStorage.removeItem(TENANT_KEY);
  } catch {
    /* ignore */
  }
}
export function getDevTenantSlug(): string | undefined {
  if (!import.meta.env.DEV) return undefined;
  return tenantOverride ?? storedTenant() ?? DEV_TENANT;
}

interface AuthHooks {
  getToken: () => string | null;
  setSession: (session: unknown | null) => void;
}
let hooks: AuthHooks = { getToken: () => null, setSession: () => {} };
export function configureApi(next: AuthHooks) {
  hooks = next;
}

export type Query = Record<string, string | number | boolean | null | undefined>;

function buildUrl(path: string, params?: Query) {
  const url = new URL(`${BASE}${path}`, window.location.origin);
  if (params) {
    for (const [key, value] of Object.entries(params)) {
      if (value !== undefined && value !== null && value !== "") url.searchParams.set(key, String(value));
    }
  }
  return url.pathname + url.search;
}

/** Which frontend this is: the API uses it to pick the refresh cookie and to refuse the wrong account type. */
export const PORTAL: "student" | "admin" = import.meta.env.VITE_PORTAL === "student" ? "student" : "admin";

function baseHeaders(extra?: Record<string, string>) {
  const headers: Record<string, string> = { Accept: "application/json", "X-Portal": PORTAL, ...extra };
  const tenantSlug = getDevTenantSlug();
  if (tenantSlug) headers["X-Tenant-Slug"] = tenantSlug;
  return headers;
}

function retryAfterSeconds(response: Response): number | undefined {
  const n = Number(response.headers.get("Retry-After"));
  return Number.isFinite(n) && n > 0 ? Math.ceil(n) : undefined;
}

async function parse<T>(response: Response): Promise<{ data: T; meta: Meta }> {
  if (response.status === 204) return { data: undefined as T, meta: {} };
  let body: any = null;
  try {
    body = await response.json();
  } catch {
    /* non-JSON error page */
  }
  if (!response.ok) {
    const err = body?.error;
    throw new ApiError(
      response.status,
      err?.code ?? "HTTP_ERROR",
      err?.message ?? `Request failed (${response.status})`,
      err?.details ?? [],
      err?.correlationId,
      retryAfterSeconds(response),
    );
  }
  return { data: body?.data as T, meta: body?.meta ?? {} };
}

let refreshing: Promise<boolean> | null = null;

export function refreshSession(): Promise<boolean> {
  refreshing ??= (async () => {
    try {
      const res = await fetch(buildUrl("/auth/refresh"), {
        method: "POST",
        credentials: "include",
        headers: baseHeaders({ "X-Requested-With": "XMLHttpRequest" }),
      });
      if (!res.ok) return false;
      const { data } = await parse<unknown>(res);
      hooks.setSession(data);
      return true;
    } catch {
      return false;
    } finally {
      setTimeout(() => (refreshing = null), 0);
    }
  })();
  return refreshing;
}

interface Options {
  method?: "GET" | "POST" | "PATCH" | "PUT" | "DELETE";
  body?: unknown;
  params?: Query;
  auth?: boolean;
  signal?: AbortSignal;
  /** Extra request headers (e.g. `Idempotency-Key` for a payment start). */
  headers?: Record<string, string>;
}

export async function request<T>(path: string, opts: Options = {}): Promise<{ data: T; meta: Meta }> {
  const { method = "GET", body, params, auth = true, signal, headers } = opts;
  const send = () => {
    const token = hooks.getToken();
    return fetch(buildUrl(path, params), {
      method,
      signal,
      credentials: "include",
      headers: baseHeaders({
        ...(body !== undefined ? { "Content-Type": "application/json" } : {}),
        ...(auth && token ? { Authorization: `Bearer ${token}` } : {}),
        ...(method !== "GET" ? { "X-Requested-With": "XMLHttpRequest" } : {}),
        ...headers,
      }),
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  };

  let response = await send();
  if (response.status === 401 && auth && path !== "/auth/login") {
    if (await refreshSession()) response = await send();
    else hooks.setSession(null);
  }
  return parse<T>(response);
}

/** Fetch a file (e.g. a CSV export) with the session's token; the caller saves the blob. */
export async function downloadFile(path: string, params?: Query): Promise<{ blob: Blob; filename: string; truncated: boolean }> {
  const send = () => {
    const token = hooks.getToken();
    return fetch(buildUrl(path, params), {
      credentials: "include",
      headers: baseHeaders(token ? { Authorization: `Bearer ${token}`, Accept: "text/csv" } : { Accept: "text/csv" }),
    });
  };
  let response = await send();
  if (response.status === 401) {
    if (await refreshSession()) response = await send();
    else hooks.setSession(null);
  }
  if (!response.ok) await parse<unknown>(response); // throws the API's ApiError
  const disposition = response.headers.get("Content-Disposition") ?? "";
  return {
    blob: await response.blob(),
    filename: /filename="([^"]+)"/.exec(disposition)?.[1] ?? "export.csv",
    truncated: response.headers.get("X-Export-Truncated") === "true",
  };
}

/** Upload one raw binary part (learning resource files). Same auth, tenant header and silent refresh as `request`. */
export async function putBinary<T>(
  path: string,
  body: Blob,
  opts: { headers?: Record<string, string>; signal?: AbortSignal } = {},
): Promise<{ data: T; meta: Meta }> {
  const send = () => {
    const token = hooks.getToken();
    return fetch(buildUrl(path), {
      method: "PUT",
      signal: opts.signal,
      credentials: "include",
      headers: baseHeaders({
        "Content-Type": "application/octet-stream",
        "X-Requested-With": "XMLHttpRequest",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...opts.headers,
      }),
      body,
    });
  };
  let response = await send();
  if (response.status === 401) {
    if (await refreshSession()) response = await send();
    else hooks.setSession(null);
  }
  return parse<T>(response);
}

/** POST raw bytes (import package ZIPs). Same auth, tenant header and silent refresh as `request`. */
export async function postBinary<T>(
  path: string,
  body: Blob,
  params?: Query,
  opts: { signal?: AbortSignal } = {},
): Promise<{ data: T; meta: Meta }> {
  const send = () => {
    const token = hooks.getToken();
    return fetch(buildUrl(path, params), {
      method: "POST",
      signal: opts.signal,
      credentials: "include",
      headers: baseHeaders({
        "Content-Type": "application/octet-stream",
        "X-Requested-With": "XMLHttpRequest",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      }),
      body,
    });
  };
  let response = await send();
  if (response.status === 401) {
    if (await refreshSession()) response = await send();
    else hooks.setSession(null);
  }
  return parse<T>(response);
}

export const api = {
  get: <T>(path: string, params?: Query) => request<T>(path, { params }),
  post: <T>(path: string, body?: unknown, headers?: Record<string, string>) =>
    request<T>(path, { method: "POST", body: body ?? {}, headers }),
  put: <T>(path: string, body: unknown) => request<T>(path, { method: "PUT", body }),
  patch: <T>(path: string, body: unknown) => request<T>(path, { method: "PATCH", body }),
  del: <T = void>(path: string) => request<T>(path, { method: "DELETE" }),
};

export async function logoutRequest() {
  try {
    await fetch(buildUrl("/auth/logout"), {
      method: "POST",
      credentials: "include",
      headers: baseHeaders({ "X-Requested-With": "XMLHttpRequest" }),
    });
  } catch {
    /* best effort */
  }
}

export interface TenantInfo {
  slug: string;
  name: string;
  type: string;
  branding: Record<string, string>;
}

export function fetchTenantInfo() {
  return request<TenantInfo>("/auth/tenant-info", { auth: false });
}

/** Field errors from the API as { fieldName: message } using camelCase names. */
export function fieldErrors(error: unknown): Record<string, string> {
  if (!(error instanceof ApiError)) return {};
  const out: Record<string, string> = {};
  for (const d of error.details) {
    if (!d.field) continue;
    const name = d.field.replace(/^body\./, "").replace(/_([a-z])/g, (_, c: string) => c.toUpperCase());
    out[name] ??= d.message;
  }
  return out;
}

const SERVER_ERROR_TEXT = "The service is temporarily unavailable. Please try again in a moment.";

/** User-facing text for an error. Server faults (5xx) never show technical wording such as
 *  "Internal server error"; the details stay in the server log. */
export function errorMessage(error: unknown) {
  if (error instanceof ApiError && error.status >= 500) return SERVER_ERROR_TEXT;
  if (error instanceof ApiError && error.status === 429) {
    // A pause explains itself; a plain rate limit gets the wait the server asked for.
    if (error.code !== "RATE_LIMITED") return error.message;
    return error.retryAfter
      ? `Too many attempts. Please wait ${error.retryAfter} second${error.retryAfter === 1 ? "" : "s"} and try again.`
      : "Too many attempts. Please wait a moment and try again.";
  }
  if (error instanceof Error) {
    return /internal server error/i.test(error.message) ? SERVER_ERROR_TEXT : error.message;
  }
  return "Something went wrong. Please try again.";
}
