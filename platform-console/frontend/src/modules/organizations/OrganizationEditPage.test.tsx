import { fireEvent, screen, waitFor } from "@testing-library/react";
import { expect, it } from "vitest";

import { ALL_PERMISSIONS, callsTo, failure, ok, stubSignedIn } from "@/test/api";
import { renderApp } from "@/test/render";

const ORG_ID = "org-1";
const DETAIL_ROUTE = `GET /api/v1/platform/organizations/${ORG_ID}`;
const UPDATE_ROUTE = `PATCH /api/v1/platform/organizations/${ORG_ID}/profile`;
const CRM_ROUTE = `GET /api/v1/platform/organizations/${ORG_ID}/crm`;
const UPDATE_CRM_ROUTE = `PATCH /api/v1/platform/organizations/${ORG_ID}/crm`;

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

const SAMPLE_ORG_DETAIL = {
  id: ORG_ID,
  name: "Acme University",
  code: "ACME_UNI",
  type: "UNIVERSITY",
  status: "ACTIVE",
  provisioning_status: "READY",
  version: 3,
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

function openEdit(
  extra: Record<string, Response | (() => Response)> = {},
  permissions = ALL_PERMISSIONS,
) {
  return stubSignedIn(
    {
      [DETAIL_ROUTE]: ok(SAMPLE_ORG_DETAIL),
      [UPDATE_ROUTE]: ok({ ...SAMPLE_ORG_DETAIL, version: 4, name: "Acme Global University" }),
      [CRM_ROUTE]: ok(SAMPLE_CRM),
      [UPDATE_CRM_ROUTE]: ok({ ...SAMPLE_CRM, version: 2, lead_source: "Partner Referral" }),
      ...extra,
    },
    permissions,
  );
}

it("pre-populates form with current values and submits version with updates", async () => {
  const calls = openEdit();
  renderApp(`/organizations/${ORG_ID}/edit`);

  expect(
    await screen.findByRole("heading", { level: 1, name: "Edit Acme University" }),
  ).toBeTruthy();
  const nameInput = screen.getByLabelText("Organization Name *") as HTMLInputElement;
  expect(nameInput.value).toBe("Acme University");

  fireEvent.change(nameInput, { target: { value: "Acme Global University" } });

  const saveBtn = screen.getByRole("button", { name: "Save Changes" });
  fireEvent.click(saveBtn);

  await waitFor(() => expect(callsTo(calls, UPDATE_ROUTE)).toHaveLength(1));
  const req = callsTo(calls, UPDATE_ROUTE)[0]!;
  const body = req.body as Record<string, unknown>;
  expect(body["version"]).toBe(3);
  expect(body["name"]).toBe("Acme Global University");
});

it("displays error message on optimistic concurrency version conflict", async () => {
  openEdit({
    [UPDATE_ROUTE]: failure(
      409,
      "VERSION_CONFLICT",
      "The resource was modified by another request",
    ),
  });
  renderApp(`/organizations/${ORG_ID}/edit`);

  await screen.findByRole("heading", { level: 1, name: "Edit Acme University" });
  const nameInput = screen.getByLabelText("Organization Name *");
  fireEvent.change(nameInput, { target: { value: "Conflicting Update" } });

  const saveBtn = screen.getByRole("button", { name: "Save Changes" });
  fireEvent.click(saveBtn);

  expect(await screen.findByText(/The resource was modified by another request/i)).toBeTruthy();
});

it("renders Section 7 and updates CRM fields when submitted", async () => {
  const calls = openEdit();
  renderApp(`/organizations/${ORG_ID}/edit`);

  await screen.findByRole("heading", { level: 1, name: "Edit Acme University" });

  expect(screen.getByText("7. Initial Administrator & Customer Details")).toBeTruthy();
  expect(screen.getByText("Initial Organization Administrator")).toBeTruthy();

  const adminEmailInput = screen.getByLabelText("Admin Email *") as HTMLInputElement;
  expect(adminEmailInput.value).toBe("alice@acme.edu");

  const leadInput = (await screen.findByLabelText("Lead Source")) as HTMLInputElement;
  expect(leadInput.value).toBe("Inbound Website");

  fireEvent.change(leadInput, { target: { value: "Partner Referral" } });

  const saveBtn = screen.getByRole("button", { name: "Save Changes" });
  fireEvent.click(saveBtn);

  await waitFor(() => expect(callsTo(calls, UPDATE_ROUTE)).toHaveLength(1));
  await waitFor(() => expect(callsTo(calls, UPDATE_CRM_ROUTE)).toHaveLength(1));

  const crmReq = callsTo(calls, UPDATE_CRM_ROUTE)[0]!;
  const crmBody = crmReq.body as Record<string, unknown>;
  expect(crmBody["version"]).toBe(1);
  expect(crmBody["lead_source"]).toBe("Partner Referral");
});
