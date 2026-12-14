import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, it } from "vitest";

import { ALL_PERMISSIONS, callsTo, ok, queryOf, stubSignedIn } from "@/test/api";
import { renderApp } from "@/test/render";

const PLATFORM = "GET /api/v1/platform/analytics";
const ORG = "GET /api/v1/platform/analytics/11111111-1111-1111-1111-111111111111";
const ID = "11111111-1111-1111-1111-111111111111";

const BUCKETS = ["2026-11-01", "2026-12-01"];
const kpi = (value: number, change: number | null = null) => ({ value, change });

const PLATFORM_DATA = {
  range: "all",
  bucket: "month",
  buckets: BUCKETS,
  windowed: false,
  kpis: {
    organizations: kpi(2),
    campuses: kpi(3),
    active_licenses: kpi(2),
    students: kpi(1500),
    courses: kpi(40),
    staff: kpi(120),
    storage_gb: kpi(12.5),
    revenue: [{ currency: "INR", value_minor: 4500000, change: null }],
  },
  charts: {
    revenue: { currencies: ["INR"], series: { INR: [100000, 4400000] } },
    new_organizations: [1, 1],
    students: [900, 1500],
    staff: [80, 120],
  },
  capacity: {
    top: [],
    near: [
      {
        id: ID,
        name: "Oakridge University",
        percent: 94,
        limit_key: "max_students",
        limit_name: "Students",
        status: "near",
      },
    ],
  },
  organizations: [
    {
      id: ID,
      name: "Oakridge University",
      code: "OAK",
      plan_name: "Pro",
      plan_status: "active",
      usage_percent: 94,
      usage_status: "near",
      usage_limit_key: "max_students",
      usage_limit_name: "Students",
      campuses: 2,
      students: 1200,
      staff: 90,
      courses: 30,
      storage_gb: 8,
    },
  ],
};

it("shows the eight cards, the panels and the organizations table, and follows the range", async () => {
  const calls = stubSignedIn({
    [PLATFORM]: (call) => ok({ ...PLATFORM_DATA, range: queryOf(call).get("range") ?? "all" }),
  });
  renderApp("/analytics");
  const heading = await screen.findByRole("heading", { level: 1, name: "Usage & Analytics" });
  expect(heading).toBeTruthy();
  const page = within(screen.getByRole("main"));
  for (const label of [
    "Organizations",
    "Campuses",
    "Active Licenses",
    "Total Students",
    "Total Courses",
    "Total Staff / Faculty",
    "Revenue Collected",
    "Total Storage Used",
  ]) {
    expect(await page.findByText(label, { selector: "p" })).toBeTruthy();
  }
  expect(page.getByText("1,500")).toBeTruthy();
  expect(page.getByText("Revenue Growth")).toBeTruthy();
  expect(page.getByText("Near Capacity (1)")).toBeTruthy();
  expect(page.getByText("Oakridge University — 94% students capacity")).toBeTruthy();
  const link = page.getByRole("link", { name: "View Analytics" });
  expect(link.getAttribute("href")).toBe(`/analytics/${ID}`);

  await userEvent.click(page.getByRole("button", { name: "30d" }));
  await page.findByText(/New in the last 30 days/);
  const last = callsTo(calls, PLATFORM).at(-1);
  expect(last && queryOf(last).get("range")).toBe("30d");
});

it("opens one organization with its plan, license and usage", async () => {
  stubSignedIn({
    [ORG]: ok({
      range: "all",
      bucket: "month",
      buckets: BUCKETS,
      organization: { id: ID, name: "Oakridge University", code: "OAK" },
      plan: {
        plan_name: "Pro",
        plan_code: "pro",
        state: "active",
        plan_start: "2026-12-01T10:00:00Z",
        plan_end: "2027-12-01T10:00:00Z",
        grace_start: "2027-12-01T10:00:00Z",
        grace_end: "2027-12-15T10:00:00Z",
      },
      license: { status: "active", key_masked: "AGNO-OAK-••••-92C1", key: null },
      admin_contact: { name: "Vikram Mehta", email: "v@oak.edu", phone: "+91 90000 00000" },
      modules: {
        enabled: [{ key: "lms", name: "LMS" }],
        locked: [{ key: "payroll", name: "Payroll" }],
        enabled_count: 1,
        total_count: 2,
      },
      usage: [
        {
          key: "max_campuses",
          name: "Campuses",
          unit: "count",
          used: 3,
          limit: 5,
          percent: 60,
          status: "ok",
        },
      ],
      breakdown: { students: 1200, faculty: 60, trainers: 10, other_staff: 20 },
      total_active_users: 1290,
      last_staff_login_at: null,
      charts: {
        students: [900, 1200],
        staff: [70, 90],
        logins: [10, 20],
        revenue: {
          currencies: [],
          series: {},
        },
      },
      kpis: {},
      revenue: [],
    }),
  });
  renderApp(`/analytics/${ID}`);
  await screen.findByRole("heading", { level: 1, name: "Oakridge University — Analytics" });
  const page = within(screen.getByRole("main"));
  expect(page.getByText("AGNO-OAK-••••-92C1")).toBeTruthy();
  expect(page.queryByRole("button", { name: "Copy license key" })).toBeNull();
  expect(page.getByText("Vikram Mehta")).toBeTruthy();
  expect(page.getByText("1 of 2 enabled")).toBeTruthy();
  expect(page.getByText("Student, Staff & Login Activity Growth")).toBeTruthy();
  expect(page.getByText("Resource Usage vs Plan Limits")).toBeTruthy();
  expect(page.getByText("Total Active Users")).toBeTruthy();
});

it("hides the export buttons without analytics.export", async () => {
  stubSignedIn(
    { [PLATFORM]: ok(PLATFORM_DATA) },
    ALL_PERMISSIONS.filter((p) => p !== "analytics.export"),
  );
  renderApp("/analytics");
  await screen.findByRole("heading", { level: 1, name: "Usage & Analytics" });
  await within(screen.getByRole("main")).findByText("Revenue Growth");
  expect(screen.queryByRole("button", { name: "Export CSV" })).toBeNull();
  expect(screen.queryByRole("button", { name: "Export PDF" })).toBeNull();
});
