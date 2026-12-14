import { screen, within } from "@testing-library/react";
import { expect, it } from "vitest";

import { ALL_PERMISSIONS, failure, ok, stubSignedIn } from "@/test/api";
import { renderApp } from "@/test/render";

const SUMMARY = "GET /api/v1/platform/dashboard/summary";
const HEALTH = "GET /api/v1/platform/dashboard/health";
const ORGS = "GET /api/v1/platform/dashboard/organizations";

const MOCK_SUMMARY = {
  organizations: { total: 6, active: 5, suspended: 1 },
  campuses: { total: 3, active: 3 },
  platform_users: { total: 3, active: 3, suspended: 0 },
  active_platform_sessions: 2,
  pending_invitations: { platform: 1, tenant: 2 },
  licenses: { active: 5, in_grace: 1, expiring_soon: 1 },
  revenue: { month_minor: 4500000, currency: "INR", overdue_invoices: 2 },
  plan_requests: { pending: 1 },
};

const MOCK_HEALTH = {
  api: "ok",
  database: "ok",
  redis: "ok",
  worker: "ok",
  checked_at: "2026-11-16T10:00:00Z",
};

const MOCK_ORGS = [
  {
    id: "00000000-0000-0000-0000-000000000001",
    name: "Apex Institute",
    code: "APEX",
    plan_name: "Enterprise",
    status: "active",
    usage_percent: 78,
    primary_contact_name: "Aarav Mehta",
    primary_contact_email: "aarav@apex.edu",
    expires_at: "2027-03-15T00:00:00Z",
  },
  {
    id: "00000000-0000-0000-0000-000000000002",
    name: "Metro University",
    code: "METRO",
    plan_name: "Pro",
    status: "in_grace",
    usage_percent: 92,
    primary_contact_name: null,
    primary_contact_email: null,
    expires_at: null,
  },
  {
    id: "00000000-0000-0000-0000-000000000003",
    name: "Summit College",
    code: "SUMMIT",
    plan_name: "No plan",
    status: "suspended",
    usage_percent: null,
    primary_contact_name: "Neha Verma",
    primary_contact_email: "neha@summit.edu",
    expires_at: null,
  },
];

function open(
  extra: Record<string, Response | (() => Response)> = {},
  permissions = ALL_PERMISSIONS,
) {
  return stubSignedIn(
    {
      [SUMMARY]: ok(MOCK_SUMMARY),
      [HEALTH]: ok(MOCK_HEALTH),
      [ORGS]: ok(MOCK_ORGS),
      ...extra,
    },
    permissions,
  );
}

async function main() {
  await screen.findByRole("heading", { level: 1, name: "Dashboard" });
  const page = within(screen.getByRole("main"));
  await page.findByText("5 active · 1 suspended");
  return page;
}

it("shows the six summary cards and the service health strip", async () => {
  open();
  renderApp("/dashboard");
  const page = await main();

  expect(page.getByText("Organizations")).toBeTruthy();
  expect(page.getByText("Campuses")).toBeTruthy();
  expect(page.getByText("3 active")).toBeTruthy();
  expect(page.getByText("Pending Invitations")).toBeTruthy();
  expect(page.getByText("Organization invitations pending")).toBeTruthy();
  expect(page.getByText("Active Licenses")).toBeTruthy();
  expect(page.getByText("1 in grace · 1 expiring soon")).toBeTruthy();
  expect(page.getByText("Monthly Revenue")).toBeTruthy();
  expect(page.getByText("2 overdue invoices")).toBeTruthy();
  expect(page.getByText("Pending Plan Requests")).toBeTruthy();
  expect(page.getByText("Waiting for approval")).toBeTruthy();

  expect(page.getByText("Service Health")).toBeTruthy();
  expect(page.getByText("API Service")).toBeTruthy();
  expect(page.getByText("Database")).toBeTruthy();
  expect(page.getByText("Redis")).toBeTruthy();
  expect(page.getByText("Background Worker")).toBeTruthy();
  expect(page.getAllByText("Operational")).toHaveLength(4);
  expect(page.getByText(/Last checked:/)).toBeTruthy();
});

it("links the plan requests card to the plan requests page", async () => {
  open();
  renderApp("/dashboard");
  const page = await main();

  const link = page.getByText("Pending Plan Requests").closest("a");
  expect(link?.getAttribute("href")).toBe("/plan-requests");
});

it("lists every organization with plan, status badge, usage bar and contact", async () => {
  open();
  renderApp("/dashboard");
  const page = await main();

  expect(await page.findByText("Apex Institute")).toBeTruthy();
  expect(page.getByText("Enterprise")).toBeTruthy();
  expect(page.getByText("Active")).toBeTruthy();
  expect(page.getByText("In grace")).toBeTruthy();
  expect(page.getByText("Suspended")).toBeTruthy();

  expect(page.getByText("78%")).toBeTruthy();
  expect(page.getByText("92%")).toBeTruthy();
  const bars = page.getAllByRole("progressbar", { name: "Overall usage" });
  expect(bars).toHaveLength(2); // the organization without a measurable usage has no bar
  expect(bars[0]?.getAttribute("aria-valuenow")).toBe("78");
  expect(page.getByText("Not available")).toBeTruthy();

  expect(page.getByText("Aarav Mehta")).toBeTruthy();
  expect(page.getByText("aarav@apex.edu")).toBeTruthy();
  const links = page.getAllByRole("link", { name: "View Analytics" });
  expect(links).toHaveLength(3);
  expect(links[0]?.getAttribute("href")).toBe("/analytics/00000000-0000-0000-0000-000000000001");
});

it("says so when there are no organizations", async () => {
  open({ [ORGS]: ok([]) });
  renderApp("/dashboard");
  const page = await main();

  expect(await page.findByText("No organizations found.")).toBeTruthy();
});

it("displays service health degradation or downtime", async () => {
  open({ [HEALTH]: ok({ ...MOCK_HEALTH, worker: "down", redis: "degraded" }) });
  renderApp("/dashboard");
  const page = await main();

  expect(page.getByText("Down")).toBeTruthy();
  expect(page.getByText("Degraded")).toBeTruthy();
});

it("renders error state on fetch failure and supports retry", async () => {
  let count = 0;
  open({
    [SUMMARY]: () => {
      count++;
      return count === 1 ? failure(500, "INTERNAL_ERROR", "Server error") : ok(MOCK_SUMMARY);
    },
  });
  const { user: person } = renderApp("/dashboard");

  expect(await screen.findByText("Could not load this")).toBeTruthy();
  await person.click(screen.getByRole("button", { name: /try again/i }));

  const page = await main();
  expect(page.getByText("Organizations")).toBeTruthy();
});

it("shows forbidden page when missing dashboard.view permission", async () => {
  open(
    {
      [SUMMARY]: failure(403, "PERMISSION_DENIED", "Denied"),
      [HEALTH]: failure(403, "PERMISSION_DENIED", "Denied"),
      [ORGS]: failure(403, "PERMISSION_DENIED", "Denied"),
    },
    ["user.view_all"],
  );
  renderApp("/dashboard");

  expect(await screen.findByText("You do not have access to this page")).toBeTruthy();
});
