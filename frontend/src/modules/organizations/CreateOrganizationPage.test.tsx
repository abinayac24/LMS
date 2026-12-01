import { fireEvent, screen, waitFor } from "@testing-library/react";
import { expect, it } from "vitest";

import { ALL_PERMISSIONS, callsTo, ok, stubSignedIn } from "@/test/api";
import { renderApp } from "@/test/render";

const CREATE = "POST /api/v1/platform/organizations";

const CREATE_SUCCESS = {
  organization: {
    id: "org-new-1",
    name: "New Corp",
    code: "NEW_CORP",
    type: "CORPORATE",
    status: "ACTIVE",
    provisioning_status: "READY",
    max_workspaces: 1,
    active_workspaces: 0,
    created_at: "2026-11-17T12:00:00Z",
    updated_at: "2026-11-17T12:00:00Z",
  },
  invitation: {
    id: "inv-1",
    email: "admin@newcorp.test",
    role: "organization_admin",
    email_queued: true,
  },
};

function openCreate(
  extra: Record<string, Response | (() => Response)> = {},
  permissions = ALL_PERMISSIONS,
) {
  return stubSignedIn({ [CREATE]: ok(CREATE_SUCCESS), ...extra }, permissions);
}

it("renders all standard sections and conditionally shows CRM fields", async () => {
  // With customer.create permission:
  openCreate({}, ["organization.create", "customer.create"]);
  renderApp("/organizations/new");

  expect(
    await screen.findByRole("heading", { level: 1, name: "Create Organization" }),
  ).toBeTruthy();
  expect(screen.getByText("1. Basic Information")).toBeTruthy();
  expect(screen.getByText("2. Localization & Formatting")).toBeTruthy();
  expect(screen.getByText("3. Legal & Tax")).toBeTruthy();
  expect(screen.getByText("4. Registered Address")).toBeTruthy();
  expect(screen.getByText("5. Primary Contact")).toBeTruthy();
  expect(screen.getByText("6. Billing & Currency")).toBeTruthy();
  expect(screen.getByText("7. Initial Administrator & Customer Details")).toBeTruthy();
  expect(screen.getByText("Internal Customer Info (CRM)")).toBeTruthy();
});

it("hides CRM internal fields when user lacks customer.create", async () => {
  // Without customer.create permission:
  openCreate({}, ["organization.create"]);
  renderApp("/organizations/new");

  expect(
    await screen.findByRole("heading", { level: 1, name: "Create Organization" }),
  ).toBeTruthy();
  expect(screen.queryByText("Internal Customer Info (CRM)")).toBeNull();
});

it("toggles custom billing address inputs when billing_same_as_registered is unchecked", async () => {
  openCreate();
  renderApp("/organizations/new");

  await screen.findByRole("heading", { level: 1, name: "Create Organization" });
  const checkbox = screen.getByRole("checkbox") as HTMLInputElement;
  expect(checkbox.checked).toBe(true);
  expect(screen.queryByLabelText("Billing Address Line 1")).toBeNull();

  fireEvent.click(checkbox);
  expect(checkbox.checked).toBe(false);
  expect(screen.getByLabelText("Billing Address Line 1")).toBeTruthy();
});

it("validates required fields before submitting", async () => {
  openCreate();
  renderApp("/organizations/new");

  await screen.findByRole("heading", { level: 1, name: "Create Organization" });
  const submitBtn = screen.getByRole("button", { name: /Create Organization/i });
  fireEvent.click(submitBtn);

  expect(await screen.findByText("Organization name is required")).toBeTruthy();
  expect(screen.getByText("Organization code is required")).toBeTruthy();
  expect(screen.getByText("Admin full name is required")).toBeTruthy();
  expect(screen.getByText("Admin email is required")).toBeTruthy();
});

it("submits create payload with Idempotency-Key header", async () => {
  const calls = openCreate();
  renderApp("/organizations/new");

  await screen.findByRole("heading", { level: 1, name: "Create Organization" });

  const nameInput = screen.getByLabelText(/Organization Name/i);
  const codeInput = screen.getByLabelText(/Organization Code/i);
  const adminNameInput = screen.getByLabelText(/Admin Full Name/i);
  const adminEmailInput = screen.getByLabelText(/Admin Email/i);

  fireEvent.change(nameInput, { target: { value: "New Corp" } });
  fireEvent.change(codeInput, { target: { value: "NEW_CORP" } });
  fireEvent.change(adminNameInput, { target: { value: "Admin User" } });
  fireEvent.change(adminEmailInput, { target: { value: "admin@newcorp.test" } });

  const submitBtn = screen.getByRole("button", { name: /Create Organization/i });
  fireEvent.click(submitBtn);

  await waitFor(() => expect(callsTo(calls, CREATE)).toHaveLength(1));
  const req = callsTo(calls, CREATE)[0]!;
  expect(req.headers["idempotency-key"]).toMatch(/^[0-9a-f-]{36}$/);
});
