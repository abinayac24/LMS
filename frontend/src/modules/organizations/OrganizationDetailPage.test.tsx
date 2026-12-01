import { fireEvent, screen, waitFor } from "@testing-library/react";
import { expect, it } from "vitest";

import { ALL_PERMISSIONS, callsTo, ok, stubSignedIn } from "@/test/api";
import { renderApp } from "@/test/render";

const ORG_ID = "org-1";
const DETAIL_ROUTE = `GET /api/v1/platform/organizations/${ORG_ID}`;
const CRM_ROUTE = `GET /api/v1/platform/organizations/${ORG_ID}/crm`;
const SUSPEND_ROUTE = `POST /api/v1/platform/organizations/${ORG_ID}/suspend`;
const ACTIVATE_ROUTE = `POST /api/v1/platform/organizations/${ORG_ID}/activate`;
const DELETE_ROUTE = `DELETE /api/v1/platform/organizations/${ORG_ID}`;

const SAMPLE_ORG_DETAIL = {
  id: ORG_ID,
  name: "Acme University",
  code: "ACME_UNI",
  type: "UNIVERSITY",
  status: "ACTIVE",
  provisioning_status: "READY",
  version: 1,
  max_workspaces: 5,
  active_workspaces: 2,
  timezone: "America/New_York",
  locale: "en",
  date_format: "YYYY-MM-DD",
  website: "https://acme.edu",
  description: "Premier university institution",
  legal_name: "Acme Higher Ed LLC",
  registration_number: "REG-999",
  tax_id: "TAX-111",
  country: "United States",
  registered_address_line1: "100 University Ave",
  registered_address_line2: "Floor 2",
  registered_city: "New York",
  registered_state: "NY",
  registered_postal_code: "10001",
  primary_contact_name: "Dr. Alice Dean",
  primary_contact_designation: "Dean of Admissions",
  primary_contact_email: "alice@acme.edu",
  primary_contact_phone: "+1-555-0199",
  primary_contact_alternate_phone: null,
  billing_same_as_registered: true,
  billing_address_line1: "100 University Ave",
  billing_address_line2: "Floor 2",
  billing_city: "New York",
  billing_state: "NY",
  billing_postal_code: "10001",
  billing_country: "United States",
  billing_contact_name: "Bob Finance",
  billing_contact_email: "finance@acme.edu",
  billing_contact_phone: "+1-555-0200",
  billing_currency: "USD",
  created_at: "2026-11-17T12:00:00Z",
  updated_at: "2026-11-17T12:00:00Z",
  created_by: null,
  updated_by: null,
  logo_reference: null,
};

const SAMPLE_CRM = {
  organization_id: ORG_ID,
  lead_source: "Inbound Website",
  internal_notes: "Key pilot institution with 200 faculty.",
  account_manager_id: null,
  account_manager_name: null,
  version: 1,
  created_at: "2026-11-17T12:00:00Z",
  updated_at: "2026-11-17T12:00:00Z",
};

function openDetail(
  extra: Record<string, Response | (() => Response)> = {},
  permissions = ALL_PERMISSIONS,
) {
  return stubSignedIn(
    {
      [DETAIL_ROUTE]: ok(SAMPLE_ORG_DETAIL),
      [CRM_ROUTE]: ok(SAMPLE_CRM),
      ...extra,
    },
    permissions,
  );
}

it("renders organization details with tabs, contacts, and badges", async () => {
  openDetail();
  renderApp(`/organizations/${ORG_ID}`);

  expect(
    await screen.findByRole("heading", { level: 1, name: "Acme University" }, { timeout: 10000 }),
  ).toBeTruthy();
  expect(screen.getByText("ACME_UNI")).toBeTruthy();
  expect(screen.getByText("UNIVERSITY")).toBeTruthy();
  expect(screen.getByText("Active")).toBeTruthy();

  // Overview tab metrics
  expect(screen.getByText("2")).toBeTruthy();
  expect(screen.getByText("/ 5 max")).toBeTruthy();
  expect(screen.getByText("America/New_York")).toBeTruthy();

  // Tab switching
  const legalTab = screen.getByRole("tab", { name: "Legal & Address" });
  fireEvent.click(legalTab);
  fireEvent.keyDown(legalTab, { key: "Enter" });
  expect(await screen.findByText("Acme Higher Ed LLC")).toBeTruthy();
  expect(screen.getByText("REG-999")).toBeTruthy();
  expect(screen.getByText("100 University Ave")).toBeTruthy();

  const contactsTab = screen.getByRole("tab", { name: "Contacts & Billing" });
  fireEvent.click(contactsTab);
  fireEvent.keyDown(contactsTab, { key: "Enter" });
  expect(await screen.findByText("Dr. Alice Dean")).toBeTruthy();
  expect(screen.getByText("alice@acme.edu")).toBeTruthy();
  expect(screen.getByText("Same as registered address")).toBeTruthy();
}, 15000);

it("displays customer CRM tab when user holds customer.view_all", async () => {
  openDetail({}, ["organization.view_all", "customer.view_all"]);
  const { user } = renderApp(`/organizations/${ORG_ID}`);

  await screen.findByRole("heading", { level: 1, name: "Acme University" }, { timeout: 10000 });
  const crmTab = screen.getByRole("tab", { name: "Customer CRM" });
  expect(crmTab).toBeTruthy();

  await user.click(crmTab);
  expect(await screen.findByText("Inbound Website")).toBeTruthy();
  expect(screen.getByText("Key pilot institution with 200 faculty.")).toBeTruthy();
}, 15000);

it("hides customer CRM tab when user lacks customer.view_all", async () => {
  openDetail({}, ["organization.view_all"]);
  renderApp(`/organizations/${ORG_ID}`);

  await screen.findByRole("heading", { level: 1, name: "Acme University" });
  expect(screen.queryByRole("tab", { name: "Customer CRM" })).toBeNull();
});

it("suspends active organization after confirmation with a reason", async () => {
  const calls = openDetail({
    [SUSPEND_ROUTE]: ok({ ...SAMPLE_ORG_DETAIL, status: "SUSPENDED" }),
  });
  renderApp(`/organizations/${ORG_ID}`);

  await screen.findByRole("heading", { level: 1, name: "Acme University" });
  const suspendBtn = screen.getByRole("button", { name: "Suspend" });
  fireEvent.click(suspendBtn);

  expect(await screen.findByRole("alertdialog")).toBeTruthy();
  expect(screen.getByText(/Suspend Acme University\?/i)).toBeTruthy();

  const reasonSelect = screen.getByLabelText("Reason");
  fireEvent.change(reasonSelect, { target: { value: "terms_violation" } });

  const confirmBtn = screen.getByRole("button", { name: "Suspend organization" });
  fireEvent.click(confirmBtn);

  await waitFor(() => expect(callsTo(calls, SUSPEND_ROUTE)).toHaveLength(1));
  expect(await screen.findByText("Organization suspended")).toBeTruthy();
});

it("activates suspended organization after confirmation", async () => {
  const calls = openDetail({
    [DETAIL_ROUTE]: ok({ ...SAMPLE_ORG_DETAIL, status: "SUSPENDED" }),
    [ACTIVATE_ROUTE]: ok({ ...SAMPLE_ORG_DETAIL, status: "ACTIVE" }),
  });
  renderApp(`/organizations/${ORG_ID}`);

  await screen.findByRole("heading", { level: 1, name: "Acme University" });
  const activateBtn = screen.getByRole("button", { name: "Activate" });
  fireEvent.click(activateBtn);

  expect(await screen.findByRole("alertdialog")).toBeTruthy();
  expect(screen.getByText(/Activate Acme University\?/i)).toBeTruthy();

  const reasonSelect = screen.getByLabelText("Reason");
  fireEvent.change(reasonSelect, { target: { value: "payment_received" } });

  const confirmBtn = screen.getByRole("button", { name: "Activate organization" });
  fireEvent.click(confirmBtn);

  await waitFor(() => expect(callsTo(calls, ACTIVATE_ROUTE)).toHaveLength(1));
  expect(await screen.findByText("Organization activated")).toBeTruthy();
});

it("hard deletes organization after destructive confirmation", async () => {
  const calls = openDetail({
    [DELETE_ROUTE]: ok({ deleted: true }),
  });
  renderApp(`/organizations/${ORG_ID}`);

  await screen.findByRole("heading", { level: 1, name: "Acme University" });
  const deleteBtn = screen.getByRole("button", { name: "Delete" });
  fireEvent.click(deleteBtn);

  expect(await screen.findByRole("alertdialog")).toBeTruthy();
  expect(screen.getByText(/Hard Delete Acme University\?/i)).toBeTruthy();

  const confirmBtn = screen.getByRole("button", { name: "Permanently delete organization" });
  fireEvent.click(confirmBtn);

  await waitFor(() => expect(callsTo(calls, DELETE_ROUTE)).toHaveLength(1));
  expect(await screen.findByText("Organization permanently deleted")).toBeTruthy();
});
