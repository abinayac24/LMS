import { screen, within } from "@testing-library/react";
import { expect, it } from "vitest";

import { ALL_PERMISSIONS, callsTo, okPage, queryOf, stubSignedIn } from "@/test/api";
import { renderApp } from "@/test/render";

const LIST = "GET /api/v1/platform/organizations";

const SAMPLE_ORGS = [
  {
    id: "org-1",
    name: "Acme University",
    code: "ACME_UNI",
    type: "UNIVERSITY",
    status: "ACTIVE",
    provisioning_status: "READY",
    max_workspaces: 5,
    active_workspaces: 2,
    created_at: "2026-11-17T12:00:00Z",
    updated_at: "2026-11-17T12:00:00Z",
  },
  {
    id: "org-2",
    name: "Beta Corp",
    code: "BETA_CORP",
    type: "CORPORATE",
    status: "SUSPENDED",
    provisioning_status: "READY",
    max_workspaces: 3,
    active_workspaces: 0,
    created_at: "2026-11-16T10:00:00Z",
    updated_at: "2026-11-16T10:00:00Z",
  },
];

function open(
  extra: Record<string, Response | (() => Response)> = {},
  permissions = ALL_PERMISSIONS,
) {
  return stubSignedIn({ [LIST]: okPage(SAMPLE_ORGS), ...extra }, permissions);
}

async function rowOf(name: string) {
  const cell = await screen.findByText(name);
  const row = cell.closest("tr");
  expect(row).toBeTruthy();
  return within(row as HTMLElement);
}

it("lists organizations with their type, workspaces, and status", async () => {
  const calls = open();
  renderApp("/organizations");

  expect(await screen.findByRole("heading", { level: 1, name: "Organizations" })).toBeTruthy();
  const acme = await rowOf("Acme University");
  expect(acme.getByText("ACME_UNI")).toBeTruthy();
  expect(acme.getByText("UNIVERSITY")).toBeTruthy();
  expect(acme.getByText("2 of 5")).toBeTruthy();
  expect(acme.getByText("Active")).toBeTruthy();

  const beta = await rowOf("Beta Corp");
  expect(beta.getByText("BETA_CORP")).toBeTruthy();
  expect(beta.getByText("CORPORATE")).toBeTruthy();
  expect(beta.getByText("0 of 3")).toBeTruthy();
  expect(beta.getByText("Suspended")).toBeTruthy();

  expect(Object.fromEntries(queryOf(callsTo(calls, LIST)[0]!))).toEqual({
    page: "1",
    page_size: "20",
    sort_by: "created_at",
    sort_order: "desc",
  });
});

it("shows 'New Organization' button when user holds organization.create", async () => {
  open({}, ["organization.view_all", "organization.create"]);
  renderApp("/organizations");

  expect(await screen.findByRole("link", { name: /New Organization/i })).toBeTruthy();
});

it("hides 'New Organization' button when user lacks organization.create", async () => {
  open({}, ["organization.view_all"]);
  renderApp("/organizations");

  await screen.findByRole("heading", { level: 1, name: "Organizations" });
  expect(screen.queryByRole("link", { name: /New Organization/i })).toBeNull();
});
