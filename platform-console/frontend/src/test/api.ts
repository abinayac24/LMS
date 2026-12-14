// A tiny fetch stub for tests: routes by "METHOD /path", records every call, and fails loudly on
// any request a test did not expect (so a stray call can never pass silently).
import { vi } from "vitest";

export interface RecordedCall {
  method: string;
  path: string;
  headers: Record<string, string>;
  body: unknown;
}

type Handler = Response | ((call: RecordedCall) => Response | Promise<Response>);

export const TOKEN = {
  access_token: "access-token-1",
  token_type: "bearer",
  expires_in: 900,
  expires_at: "2099-01-01T00:00:00Z",
  session_id: "session-1",
  next_step: "none",
};

// Every permission the portal's menus and pages look at (a "full authority" user).
export const ALL_PERMISSIONS = [
  "analytics.export",
  "analytics.view",
  "audit_event.view_all",
  "dashboard.view",
  "institution.view_all",
  "invitation.create",
  "invitation.delete",
  "invitation.update",
  "invitation.view_all",
  "license.export",
  "license.manage",
  "license.view",
  "notification.update_settings",
  "notification.view_settings",
  "plan.create",
  "plan.delete",
  "plan.update",
  "plan.view",
  "organization.create",
  "organization.delete",
  "organization.manage",
  "organization.update",
  "organization.view_all",
  "customer.view_all",
  "customer.update",
  "customer.create",
  "role.create",
  "role.delete",
  "role.update",
  "role.view_all",
  "role_assignment.create",
  "role_assignment.delete",
  "role_assignment.update",
  "role_assignment.view_all",
  "session.delete_all",
  "session.view_all",
  "user.update",
  "user.view_all",
  "workspace.view_all",
];

export const ME = {
  user_id: "user-1",
  email: "admin@example.test",
  full_name: "Ada Admin",
  account_type: "PLATFORM",
  organizations: [],
  workspaces: [],
  platform_roles: ["platform_owner"],
  permissions: ALL_PERMISSIONS,
};

// The signed-in user with only `permissions`.
export function meWith(permissions: string[]) {
  return { ...ME, permissions };
}

export function ok(data: unknown, message = "OK"): Response {
  return Response.json({ success: true, message, data, meta: { request_id: "req-12345678" } });
}

// A paginated list in the standard envelope (meta carries the pagination fields).
export function okPage(
  items: unknown[],
  meta: { page?: number; page_size?: number; total?: number; total_pages?: number } = {},
): Response {
  const total = meta.total ?? items.length;
  const pageSize = meta.page_size ?? 20;
  return Response.json({
    success: true,
    message: "OK",
    data: items,
    meta: {
      request_id: "req-12345678",
      page: meta.page ?? 1,
      page_size: pageSize,
      total,
      total_pages: meta.total_pages ?? (total ? Math.ceil(total / pageSize) : 0),
    },
  });
}

// The query string of a recorded call, for assertions on what the table asked the server for.
export function queryOf(call: RecordedCall): URLSearchParams {
  return new URLSearchParams(call.path.split("?")[1] ?? "");
}

export function failure(
  status: number,
  code: string,
  message: string,
  details: Array<Record<string, unknown>> = [],
): Response {
  return Response.json(
    { success: false, message, error: { code, details }, meta: { request_id: "req-12345678" } },
    { status },
  );
}

export function stubApi(routes: Record<string, Handler>): RecordedCall[] {
  const calls: RecordedCall[] = [];
  vi.stubGlobal(
    "fetch",
    vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const method = (init?.method ?? "GET").toUpperCase();
      const path = String(input);
      const headers: Record<string, string> = {};
      for (const [name, value] of Object.entries((init?.headers ?? {}) as Record<string, string>)) {
        headers[name.toLowerCase()] = value;
      }
      const body = typeof init?.body === "string" ? (JSON.parse(init.body) as unknown) : undefined;
      const call: RecordedCall = { method, path, headers, body };
      calls.push(call);
      // An exact "METHOD /path?query" key wins; otherwise "METHOD /path" matches any query.
      const handler = routes[`${method} ${path}`] ?? routes[`${method} ${path.split("?")[0]}`];
      if (!handler) {
        throw new Error(`unexpected request: ${method} ${path}`);
      }
      return typeof handler === "function" ? handler(call) : handler.clone();
    }),
  );
  return calls;
}

// Stub the API for a signed-in Super Admin who holds `permissions`, plus the page's own routes.
export function stubSignedIn(
  routes: Record<string, Handler>,
  permissions: string[] = ALL_PERMISSIONS,
): RecordedCall[] {
  return stubApi({
    "POST /api/v1/platform/auth/refresh": ok(TOKEN),
    "GET /api/v1/platform/auth/me": ok({ ...ME, permissions }),
    ...routes,
  });
}

export function callsTo(calls: RecordedCall[], key: string): RecordedCall[] {
  // "METHOD /path" counts every call to that path whatever its query string.
  return calls.filter(
    (call) =>
      `${call.method} ${call.path}` === key || `${call.method} ${call.path.split("?")[0]}` === key,
  );
}

// Everything a page could use to persist something: web storage, cookies and the address bar.
export function everythingPersisted(): string {
  const entries: string[] = [];
  for (const store of [window.localStorage, window.sessionStorage]) {
    for (let index = 0; index < store.length; index += 1) {
      const key = store.key(index) ?? "";
      entries.push(`${key}=${store.getItem(key) ?? ""}`);
    }
  }
  return [...entries, document.cookie, window.location.href].join("\n");
}
