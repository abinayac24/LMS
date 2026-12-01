import { screen, within } from "@testing-library/react";
import { expect, it } from "vitest";

import { ALL_PERMISSIONS, failure, ok, stubSignedIn } from "@/test/api";
import { renderApp } from "@/test/render";

const SUMMARY = "GET /api/v1/platform/dashboard/summary";
const HEALTH = "GET /api/v1/platform/dashboard/health";

const MOCK_SUMMARY = {
  organizations: { total: 5, active: 4, suspended: 1 },
  workspaces: { total: 12, active: 10 },
  platform_users: { total: 3, active: 3, suspended: 0 },
  active_platform_sessions: 2,
  pending_invitations: { platform: 1, tenant: 4 },
};

const MOCK_ZERO_SUMMARY = {
  organizations: { total: 0, active: 0, suspended: 0 },
  workspaces: { total: 0, active: 0 },
  platform_users: { total: 1, active: 1, suspended: 0 },
  active_platform_sessions: 1,
  pending_invitations: { platform: 0, tenant: 0 },
};

const MOCK_HEALTH = {
  api: "ok",
  database: "ok",
  redis: "ok",
  worker: "ok",
  checked_at: "2026-11-16T10:00:00Z",
};

function open(
  extra: Record<string, Response | (() => Response)> = {},
  permissions = ALL_PERMISSIONS,
) {
  return stubSignedIn(
    {
      [SUMMARY]: ok(MOCK_SUMMARY),
      [HEALTH]: ok(MOCK_HEALTH),
      ...extra,
    },
    permissions,
  );
}

async function main(zeroState = false) {
  await screen.findByRole("heading", { level: 1, name: "Dashboard" });
  const page = within(screen.getByRole("main"));
  if (zeroState) {
    await page.findByText(/No organizations yet/);
  } else {
    await page.findByText("4 active · 1 suspended");
  }
  return page;
}

it("renders dashboard kpi metrics and service health correctly", async () => {
  open();
  renderApp("/dashboard");
  const page = await main();

  expect(page.getByText("Organizations")).toBeTruthy();
  expect(page.getByText("4 active · 1 suspended")).toBeTruthy();

  expect(page.getByText("Workspaces")).toBeTruthy();
  expect(page.getByText("12")).toBeTruthy();
  expect(page.getByText("10 active")).toBeTruthy();

  expect(page.getByText("Platform Users")).toBeTruthy();
  expect(page.getByText("3")).toBeTruthy();

  expect(page.getByText("Active Platform Sessions")).toBeTruthy();
  expect(page.getByText("2")).toBeTruthy();

  expect(page.getByText("Pending Invitations")).toBeTruthy();
  expect(page.getByText("1 platform · 4 tenant")).toBeTruthy();
  expect(page.getAllByText("5")).toHaveLength(2); // Organizations count and Pending Invitations total

  expect(page.getByText("Service Health")).toBeTruthy();
  expect(page.getByText("API Service")).toBeTruthy();
  expect(page.getByText("Database")).toBeTruthy();
  expect(page.getByText("Redis")).toBeTruthy();
  expect(page.getByText("Background Worker")).toBeTruthy();
  expect(page.getAllByText("Operational")).toHaveLength(4);
});

it("displays zero-state banner when there are no organizations", async () => {
  open({ [SUMMARY]: ok(MOCK_ZERO_SUMMARY) });
  renderApp("/dashboard");
  const page = await main(true);

  expect(
    page.getByText(
      /No organizations yet\. Organizations created will appear in the metrics summary below\./i,
    ),
  ).toBeTruthy();
  expect(page.getAllByText("0")).toHaveLength(3); // organizations (0), workspaces (0), invitations (0)
});

it("displays service health degradation or downtime", async () => {
  const degradedHealth = {
    ...MOCK_HEALTH,
    worker: "down",
    redis: "degraded",
  };
  open({ [HEALTH]: ok(degradedHealth) });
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
    [HEALTH]: ok(MOCK_HEALTH),
  });
  const { user: person } = renderApp("/dashboard");

  expect(await screen.findByText("Could not load this")).toBeTruthy();
  const retryButton = screen.getByRole("button", { name: /try again/i });
  await person.click(retryButton);

  const page = await main();
  expect(page.getByText("Organizations")).toBeTruthy();
  expect(page.getByText("4 active · 1 suspended")).toBeTruthy();
});

it("shows forbidden page when missing dashboard.view permission", async () => {
  open(
    {
      [SUMMARY]: failure(403, "PERMISSION_DENIED", "Denied"),
      [HEALTH]: failure(403, "PERMISSION_DENIED", "Denied"),
    },
    ["user.view_all"],
  );
  renderApp("/dashboard");

  expect(await screen.findByText("You do not have access to this page")).toBeTruthy();
});
