import { screen, waitFor, within } from "@testing-library/react";
import { expect, it } from "vitest";

import { hasSession } from "@/auth/session";
import {
  callsTo,
  everythingPersisted,
  failure,
  ME,
  meWith,
  ok,
  okPage,
  stubApi,
  TOKEN,
} from "@/test/api";
import { renderApp } from "@/test/render";

const REFRESH = "POST /api/v1/platform/auth/refresh";
const LOGIN = "POST /api/v1/platform/auth/login";
const LOGOUT = "POST /api/v1/platform/auth/logout";
const ME_ROUTE = "GET /api/v1/platform/auth/me";
const PREVIEW = "POST /api/v1/invitations/preview";
// What the Audit Management page asks for when it opens.
const AUDIT_ROUTES = {
  "GET /api/v1/platform/audit-events": okPage([]),
  "GET /api/v1/platform/audit-events/actions": ok([]),
  "GET /api/v1/platform/organizations": okPage([]),
};

const NO_COOKIE = failure(401, "INVALID_REFRESH_TOKEN", "Invalid or expired refresh token");
const LINK_TOKEN =
  "0b1d7a54-2b8c-4a35-9a43-3f2e5c3c8a11.QUJDREVGR0hJSktMTU5PUFFSU1RVVldYWVowMTIzNDU";

function dashboard() {
  return screen.findByRole("heading", { level: 1, name: "Dashboard" });
}

async function fillAndSubmitSignIn(user: ReturnType<typeof renderApp>["user"]) {
  await user.type(await screen.findByLabelText("Email"), "admin@example.test");
  await user.type(screen.getByLabelText("Password"), "a long passphrase 42");
  await user.click(screen.getByRole("button", { name: "Sign in" }));
}

it("sends a signed-out visitor to sign in, remembering where they were going", async () => {
  stubApi({ [REFRESH]: NO_COOKIE });
  const { router } = renderApp("/platform-users?status=ACTIVE");
  expect(await screen.findByRole("heading", { name: "Super Admin sign in" })).toBeTruthy();
  expect(router.state.location.pathname).toBe("/login");
  expect(new URLSearchParams(router.state.location.search).get("next")).toBe(
    "/platform-users?status=ACTIVE",
  );
});

it("restores a session from the refresh cookie and shows the dashboard", async () => {
  stubApi({ [REFRESH]: ok(TOKEN), [ME_ROUTE]: ok(ME) });
  renderApp("/dashboard");
  await dashboard();
  expect(screen.getAllByText("Ada Admin").length).toBeGreaterThan(0);
  expect(hasSession()).toBe(true);
  expect(everythingPersisted()).not.toContain("access-token-1");
});

it("opens / on the dashboard", async () => {
  stubApi({ [REFRESH]: ok(TOKEN), [ME_ROUTE]: ok(ME) });
  const { router } = renderApp("/");
  await dashboard();
  expect(router.state.location.pathname).toBe("/dashboard");
});

it("takes someone on /login who is already signed in on to the dashboard", async () => {
  stubApi({ [REFRESH]: ok(TOKEN), [ME_ROUTE]: ok(ME) });
  const { router } = renderApp("/login");
  await dashboard();
  expect(router.state.location.pathname).toBe("/dashboard");
});

it("signs in through the form and returns to the page they asked for", async () => {
  const calls = stubApi({
    [REFRESH]: NO_COOKIE,
    [LOGIN]: ok(TOKEN),
    [ME_ROUTE]: ok(ME),
  });
  const { router, user } = renderApp("/login?next=%2Fpermissions");
  await fillAndSubmitSignIn(user);
  await waitFor(() => expect(router.state.location.pathname).toBe("/permissions"));
  expect(callsTo(calls, ME_ROUTE)[0]?.headers["authorization"]).toBe("Bearer access-token-1");
  expect(everythingPersisted()).not.toContain("access-token-1");
  expect(router.state.location.search).not.toContain("access-token-1");
});

it("ignores an off-site return address after sign in", async () => {
  stubApi({ [REFRESH]: NO_COOKIE, [LOGIN]: ok(TOKEN), [ME_ROUTE]: ok(ME) });
  const { router, user } = renderApp("/login?next=https%3A%2F%2Fevil.example%2Fx");
  await fillAndSubmitSignIn(user);
  await dashboard();
  expect(router.state.location.pathname).toBe("/dashboard");
});

it("tells an account without a Super Admin role so, and lets it sign out", async () => {
  const calls = stubApi({
    [REFRESH]: ok(TOKEN),
    [ME_ROUTE]: failure(403, "PLATFORM_ACCESS_DENIED", "Platform access denied"),
    [LOGOUT]: ok({ status: "logged_out" }),
  });
  const { user } = renderApp("/dashboard");
  expect(await screen.findByRole("heading", { name: "No Super Admin access" })).toBeTruthy();
  await user.click(screen.getByRole("button", { name: "Sign out" }));
  expect(await screen.findByRole("heading", { name: "Super Admin sign in" })).toBeTruthy();
  expect(callsTo(calls, LOGOUT)).toHaveLength(1);
  expect(hasSession()).toBe(false);
});

it("signs out from the shell: calls the server, forgets the token, shows sign in", async () => {
  const calls = stubApi({
    [REFRESH]: ok(TOKEN),
    [ME_ROUTE]: ok(ME),
    [LOGOUT]: ok({ status: "logged_out" }),
  });
  const { router, user } = renderApp("/dashboard");
  await dashboard();
  await user.click(screen.getByRole("button", { name: "Sign out" }));
  expect(await screen.findByRole("heading", { name: "Super Admin sign in" })).toBeTruthy();
  expect(callsTo(calls, LOGOUT)[0]?.headers["x-requested-with"]).toBe("agnohire");
  expect(hasSession()).toBe(false);
  expect(router.state.location.pathname).toBe("/login");
});

it("shows an error with a retry when the server cannot be reached at load time", async () => {
  let attempts = 0;
  stubApi({
    [REFRESH]: () => {
      attempts += 1;
      if (attempts === 1) {
        throw new TypeError("network down");
      }
      return ok(TOKEN);
    },
    [ME_ROUTE]: ok(ME),
  });
  const { user } = renderApp("/dashboard");
  expect(await screen.findByRole("heading", { name: "Something went wrong" })).toBeTruthy();
  await user.click(screen.getByRole("button", { name: "Try again" }));
  await dashboard();
});

it("makes ONE refresh request even under React StrictMode (which mounts twice)", async () => {
  // A second refresh with the same single-use cookie would make the server end the session.
  const calls = stubApi({ [REFRESH]: ok(TOKEN), [ME_ROUTE]: ok(ME) });
  renderApp("/dashboard", { strict: true });
  await dashboard();
  expect(callsTo(calls, REFRESH)).toHaveLength(1);
});

it("shows the invitation page without touching the session, then continues to sign in", async () => {
  window.history.replaceState(null, "", `/accept-invitation#token=${LINK_TOKEN}`);
  const calls = stubApi({
    [PREVIEW]: ok({
      email: "new-admin@example.test",
      scope: "platform",
      expires_at: "2099-01-01T00:00:00Z",
    }),
    [REFRESH]: NO_COOKIE,
  });
  renderApp("/accept-invitation");
  await screen.findByRole("heading", { name: "Set up your account" });
  expect(callsTo(calls, REFRESH)).toHaveLength(0); // the public page never refreshes a session
  expect(window.location.hash).toBe("");
  expect(window.location.href).not.toContain(LINK_TOKEN);
  expect(hasSession()).toBe(false);
});

it("moves from the invitation page to sign in when asked", async () => {
  window.history.replaceState(null, "", `/accept-invitation#token=${LINK_TOKEN}&name=Ada`);
  stubApi({
    [PREVIEW]: ok({
      email: "new-admin@example.test",
      scope: "platform",
      expires_at: "2099-01-01T00:00:00Z",
    }),
    "POST /api/v1/invitations/accept": ok({ status: "accepted" }),
    [REFRESH]: NO_COOKIE,
  });
  const { router, user } = renderApp("/accept-invitation");
  await screen.findByRole("heading", { name: "Set up your account" });
  await user.type(screen.getByLabelText("Password"), "orange giraffe ladder 1979");
  await user.type(screen.getByLabelText("Confirm password"), "orange giraffe ladder 1979");
  await user.click(screen.getByRole("button", { name: "Create account" }));
  await screen.findByRole("heading", { name: "Your account is ready" });
  await user.click(screen.getByRole("button", { name: "Go to sign in" }));
  expect(await screen.findByRole("heading", { name: "Super Admin sign in" })).toBeTruthy();
  await waitFor(() => expect(router.state.location.pathname).toBe("/login"));
});

// ------------------------------ menu, deep links and permissions ------------------------------

function sidebar() {
  return screen.getByRole("navigation", { name: "Super Admin modules" });
}

it("lists the 8 modules for a user who holds every permission, none marked Soon", async () => {
  stubApi({ [REFRESH]: ok(TOKEN), [ME_ROUTE]: ok(ME) });
  renderApp("/dashboard");
  await dashboard();
  // On the Dashboard no module is expanded, so there is exactly one link per module.
  expect(within(sidebar()).getAllByRole("link")).toHaveLength(8);
  expect(within(sidebar()).queryByText("Soon")).toBeNull();
  const names = within(sidebar())
    .getAllByRole("link")
    .map((link) => link.textContent ?? "");
  expect(names.some((n) => n.startsWith("Plans and Billing"))).toBe(true);
  expect(names.some((n) => n.startsWith("Audit Management"))).toBe(true);
  expect(names.some((n) => n.startsWith("License Management"))).toBe(true);
});

it("shows only the modules the user's permissions open", async () => {
  stubApi({ [REFRESH]: ok(TOKEN), [ME_ROUTE]: ok(meWith(["dashboard.view", "user.view_all"])) });
  renderApp("/dashboard");
  await dashboard();
  const names = within(sidebar())
    .getAllByRole("link")
    .map((link) => link.textContent ?? "");
  expect(names.some((n) => n.startsWith("Platform User Management"))).toBe(true);
  expect(names.some((n) => n.startsWith("Roles and Permissions"))).toBe(false);
  expect(names.some((n) => n.startsWith("Organization Management"))).toBe(false);
  expect(names.some((n) => n.startsWith("Dashboard"))).toBe(true);
});

it("shows the 404 page for a module that does not exist", async () => {
  stubApi({ [REFRESH]: ok(TOKEN), [ME_ROUTE]: ok(ME) });
  renderApp("/billing-portal");
  expect(await screen.findByRole("heading", { name: "Page not found" })).toBeTruthy();
});

it("shows License Management as Forbidden without license.view and fetches nothing for it", async () => {
  const calls = stubApi({ [REFRESH]: ok(TOKEN), [ME_ROUTE]: ok(meWith(["dashboard.view"])) });
  renderApp("/licenses");
  expect(
    await screen.findByRole("heading", { name: "You do not have access to this page" }),
  ).toBeTruthy();
  expect(calls.map((c) => `${c.method} ${c.path}`).sort()).toEqual([ME_ROUTE, REFRESH].sort());
});

it("shows a page without the permission as Forbidden and fetches nothing for it", async () => {
  const calls = stubApi({ [REFRESH]: ok(TOKEN), [ME_ROUTE]: ok(meWith(["dashboard.view"])) });
  renderApp("/roles");
  expect(
    await screen.findByRole("heading", { name: "You do not have access to this page" }),
  ).toBeTruthy();
  expect(calls.map((c) => `${c.method} ${c.path}`).sort()).toEqual([ME_ROUTE, REFRESH].sort());
});

it("shows the 404 page for an unknown address", async () => {
  stubApi({ [REFRESH]: ok(TOKEN), [ME_ROUTE]: ok(ME) });
  renderApp("/no-such-page");
  expect(await screen.findByRole("heading", { name: "Page not found" })).toBeTruthy();
});

it("opens the navigation drawer on small screens and closes it after navigating", async () => {
  stubApi({ [REFRESH]: ok(TOKEN), [ME_ROUTE]: ok(ME), ...AUDIT_ROUTES });
  const { user } = renderApp("/dashboard");
  await dashboard();
  await user.click(screen.getByRole("button", { name: "Open navigation" }));
  const dialog = await screen.findByRole("dialog");
  await user.click(within(dialog).getByRole("link", { name: /Audit Management/ }));
  await screen.findByRole("heading", { level: 1, name: "Audit Management" });
  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
});

it("marks the current module in the menu and shows breadcrumbs", async () => {
  stubApi({ [REFRESH]: ok(TOKEN), [ME_ROUTE]: ok(ME), ...AUDIT_ROUTES });
  renderApp("/audit");
  await screen.findByRole("heading", { level: 1, name: "Audit Management" });
  const current = within(sidebar()).getByRole("link", { current: "page" });
  expect(current.textContent).toContain("Audit Management");
  expect(
    within(screen.getByRole("navigation", { name: "Breadcrumb" })).getByText("Audit Management"),
  ).toBeTruthy();
});

it("never puts the access token in storage, cookies or the address", async () => {
  stubApi({ [REFRESH]: ok(TOKEN), [ME_ROUTE]: ok(ME), ...AUDIT_ROUTES });
  const { router, user } = renderApp("/dashboard");
  await dashboard();
  await user.click(within(sidebar()).getByRole("link", { name: /Audit Management/ }));
  await screen.findByRole("heading", { level: 1, name: "Audit Management" });
  expect(hasSession()).toBe(true);
  expect(everythingPersisted()).not.toContain("access-token-1");
  expect(router.state.location.pathname + router.state.location.search).not.toContain(
    "access-token-1",
  );
});
