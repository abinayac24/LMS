import { screen, waitFor, within } from "@testing-library/react";
import { expect, it } from "vitest";

import { ALL_PERMISSIONS, callsTo, failure, ok, okPage, queryOf, stubSignedIn } from "@/test/api";
import { ROLES, invitation } from "@/test/fixtures";
import { renderApp } from "@/test/render";

const LIST = "GET /api/v1/platform/invitations";
const RESEND = "POST /api/v1/platform/invitations/inv-1/resend";
const REVOKE = "POST /api/v1/platform/invitations/inv-1/revoke";

const PENDING = invitation();
const ACCEPTED = invitation({ id: "inv-2", email: "done@example.test", status: "ACCEPTED" });

function open(
  extra: Record<string, Response | (() => Response)> = {},
  permissions = ALL_PERMISSIONS,
) {
  return stubSignedIn(
    {
      [LIST]: okPage([PENDING, ACCEPTED]),
      "GET /api/v1/platform/roles": okPage(ROLES),
      ...extra,
    },
    permissions,
  );
}

async function rowOf(email: string) {
  const row = (await screen.findByText(email)).closest("tr");
  expect(row).toBeTruthy();
  return within(row as HTMLElement);
}

it("lists only platform invitations with their role and status", async () => {
  const calls = open();
  renderApp("/platform-users/invitations");
  expect(await screen.findByRole("heading", { level: 1, name: "Invitations" })).toBeTruthy();
  const pending = await rowOf("new.person@example.test");
  expect(pending.getByText("Pending")).toBeTruthy();
  await waitFor(() => expect(pending.getByText("Platform Auditor")).toBeTruthy());
  expect((await rowOf("done@example.test")).getByText("Accepted")).toBeTruthy();
  const query = queryOf(callsTo(calls, LIST)[0]!);
  expect(query.get("scope")).toBe("platform"); // never the tenant invitations
  expect(query.get("sort_by")).toBe("created_at");
});

it("filters by status and finds an invitation by exact email", async () => {
  const calls = open();
  const { user: person } = renderApp("/platform-users/invitations");
  await screen.findByText("new.person@example.test");
  await person.selectOptions(screen.getByLabelText("Status"), "PENDING");
  await waitFor(() => expect(queryOf(callsTo(calls, LIST).at(-1)!).get("status")).toBe("PENDING"));
  await person.type(
    screen.getByLabelText("Find by email address (exact)"),
    "new.person@example.test",
  );
  await person.click(screen.getByRole("button", { name: "Search" }));
  await waitFor(() =>
    expect(queryOf(callsTo(calls, LIST).at(-1)!).get("email")).toBe("new.person@example.test"),
  );
});

it("resends a pending invitation with a fresh Idempotency-Key each time", async () => {
  const calls = open({ [RESEND]: ok(invitation({ email_queued: true, resend_count: 1 })) });
  const { user: person } = renderApp("/platform-users/invitations");
  const row = await rowOf("new.person@example.test");
  for (let click = 0; click < 2; click += 1) {
    await person.click(row.getByRole("button", { name: "Row actions" }));
    await person.click(await screen.findByRole("menuitem", { name: "Resend invitation" }));
    await waitFor(() => expect(callsTo(calls, RESEND)).toHaveLength(click + 1));
  }
  const [first, second] = callsTo(calls, RESEND);
  expect(first?.headers["idempotency-key"]).toMatch(/^[0-9a-f-]{36}$/);
  expect(first?.headers["idempotency-key"]).not.toBe(second?.headers["idempotency-key"]);
  expect(await screen.findAllByText("Invitation resent")).toBeTruthy();
});

it("warns when the resent email could not be queued", async () => {
  open({ [RESEND]: ok(invitation({ email_queued: false })) });
  const { user: person } = renderApp("/platform-users/invitations");
  const row = await rowOf("new.person@example.test");
  await person.click(row.getByRole("button", { name: "Row actions" }));
  await person.click(await screen.findByRole("menuitem", { name: "Resend invitation" }));
  expect(await screen.findByText(/could not be queued/)).toBeTruthy();
});

it("revokes only after a confirmation", async () => {
  const calls = open({ [REVOKE]: ok(invitation({ status: "REVOKED" })) });
  const { user: person } = renderApp("/platform-users/invitations");
  const row = await rowOf("new.person@example.test");
  await person.click(row.getByRole("button", { name: "Row actions" }));
  await person.click(await screen.findByRole("menuitem", { name: "Revoke invitation" }));

  const dialog = await screen.findByRole("alertdialog", { name: "Revoke this invitation?" });
  expect(dialog.textContent).toContain("new.person@example.test");
  await person.click(within(dialog).getByRole("button", { name: "Cancel" }));
  await waitFor(() => expect(screen.queryByRole("alertdialog")).toBeNull());
  expect(callsTo(calls, REVOKE)).toHaveLength(0);

  await person.click(row.getByRole("button", { name: "Row actions" }));
  await person.click(await screen.findByRole("menuitem", { name: "Revoke invitation" }));
  await person.click(
    within(await screen.findByRole("alertdialog")).getByRole("button", {
      name: "Revoke invitation",
    }),
  );
  await waitFor(() => expect(callsTo(calls, REVOKE)).toHaveLength(1));
  expect(await screen.findByText("Invitation revoked")).toBeTruthy();
});

it("explains a refused revoke and keeps the dialog open", async () => {
  open({ [REVOKE]: failure(409, "INVITATION_NOT_PENDING", "x") });
  const { user: person } = renderApp("/platform-users/invitations");
  const row = await rowOf("new.person@example.test");
  await person.click(row.getByRole("button", { name: "Row actions" }));
  await person.click(await screen.findByRole("menuitem", { name: "Revoke invitation" }));
  await person.click(
    within(await screen.findByRole("alertdialog")).getByRole("button", {
      name: "Revoke invitation",
    }),
  );
  expect(await screen.findByText("Only a pending invitation can be revoked.")).toBeTruthy();
  expect(screen.getByRole("alertdialog")).toBeTruthy();
});

it("offers no actions on an invitation that is no longer pending", async () => {
  open();
  renderApp("/platform-users/invitations");
  const done = await rowOf("done@example.test");
  expect(done.queryByRole("button", { name: "Row actions" })).toBeNull();
});

it("shows only the actions the user may take", async () => {
  open({}, ["dashboard.view", "invitation.view_all", "invitation.update"]);
  const { user: person } = renderApp("/platform-users/invitations");
  const row = await rowOf("new.person@example.test");
  await person.click(row.getByRole("button", { name: "Row actions" }));
  expect(await screen.findByRole("menuitem", { name: "Resend invitation" })).toBeTruthy();
  expect(screen.queryByRole("menuitem", { name: "Revoke invitation" })).toBeNull();
  expect(screen.queryByRole("button", { name: "Invite user" })).toBeNull();
});

it("is not reachable without invitation.view_all, and fetches nothing", async () => {
  const calls = open({}, ["dashboard.view", "user.view_all"]);
  renderApp("/platform-users/invitations");
  expect(
    await screen.findByRole("heading", { name: "You do not have access to this page" }),
  ).toBeTruthy();
  expect(callsTo(calls, LIST)).toHaveLength(0);
});

it("shows an empty state when there are no invitations", async () => {
  open({ [LIST]: okPage([]) });
  renderApp("/platform-users/invitations");
  expect(await screen.findByText("No invitations")).toBeTruthy();
});
