import { screen, waitFor, within } from "@testing-library/react";
import { expect, it } from "vitest";

import { ALL_PERMISSIONS, callsTo, failure, ok, okPage, queryOf, stubSignedIn } from "@/test/api";
import { ME_ID, ROLES, assignment, invitation, user } from "@/test/fixtures";
import { chooseRole } from "@/test/dialogs";
import { renderApp } from "@/test/render";

const USERS = "GET /api/v1/platform/users";
const ROLES_ROUTE = "GET /api/v1/platform/roles";
const INVITE = "POST /api/v1/platform/invitations";

const BEA = user();
const ME_ROW = user({
  id: ME_ID,
  email: "admin@example.test",
  full_name: "Ada Admin",
  roles: [assignment()],
});
const SUSPENDED = user({
  id: "user-3",
  email: "cy@example.test",
  full_name: "Cy Admin",
  status: "SUSPENDED",
  roles: [],
});

function open(
  extra: Record<string, Response | (() => Response)> = {},
  permissions = ALL_PERMISSIONS,
) {
  return stubSignedIn(
    { [USERS]: okPage([BEA, ME_ROW, SUSPENDED]), [ROLES_ROUTE]: okPage(ROLES), ...extra },
    permissions,
  );
}

async function rowOf(name: string) {
  // The name is a link in the table (the top bar also prints the signed-in user's name as text).
  const row = (await screen.findByRole("link", { name })).closest("tr");
  expect(row).toBeTruthy();
  return within(row as HTMLElement);
}

it("lists platform users with status and roles, newest first", async () => {
  const calls = open();
  renderApp("/platform-users");
  expect(await screen.findByRole("heading", { level: 1, name: "Platform users" })).toBeTruthy();
  expect(await screen.findByText("Bea Admin")).toBeTruthy();
  expect(screen.getByText("bea@example.test")).toBeTruthy();
  const bea = await rowOf("Bea Admin");
  expect(bea.getByText("Active")).toBeTruthy();
  expect(bea.getByText("Platform Auditor")).toBeTruthy();
  const cy = await rowOf("Cy Admin");
  expect(cy.getByText("Suspended")).toBeTruthy();
  expect(cy.getByText("No role")).toBeTruthy();

  const query = queryOf(callsTo(calls, USERS)[0]!);
  expect(Object.fromEntries(query)).toEqual({
    page: "1",
    page_size: "20",
    sort_by: "created_at",
    sort_order: "desc",
  });
});

it("searches, filters and sorts on the server, and keeps the view in the address", async () => {
  const calls = open();
  const { user: person, router } = renderApp("/platform-users");
  await screen.findByText("Bea Admin");

  await person.type(screen.getByLabelText("Search by name or email"), "bea");
  await person.click(screen.getByRole("button", { name: "Search" }));
  await waitFor(() => expect(queryOf(callsTo(calls, USERS).at(-1)!).get("q")).toBe("bea"));

  await person.selectOptions(await screen.findByLabelText("Status"), "SUSPENDED");
  await waitFor(() =>
    expect(queryOf(callsTo(calls, USERS).at(-1)!).get("status")).toBe("SUSPENDED"),
  );

  await person.selectOptions(await screen.findByLabelText("Role"), "role-desk");
  await waitFor(() =>
    expect(queryOf(callsTo(calls, USERS).at(-1)!).get("role_id")).toBe("role-desk"),
  );

  await person.click(
    within(screen.getByRole("columnheader", { name: /Name/ })).getByRole("button"),
  );
  await waitFor(() => {
    const last = queryOf(callsTo(calls, USERS).at(-1)!);
    expect(last.get("sort_by")).toBe("full_name");
    expect(last.get("sort_order")).toBe("asc");
  });
  expect(router.state.location.search).toContain("status=SUSPENDED");
  expect(router.state.location.search).toContain("role_id=role-desk");
});

it("refuses a one-letter search without asking the server", async () => {
  const calls = open();
  const { user: person } = renderApp("/platform-users");
  await screen.findByText("Bea Admin");
  const before = callsTo(calls, USERS).length;
  await person.type(screen.getByLabelText("Search by name or email"), "b");
  await person.click(screen.getByRole("button", { name: "Search" }));
  expect(screen.getByText("Enter at least 2 characters.")).toBeTruthy();
  expect(callsTo(calls, USERS)).toHaveLength(before);
});

it("shows an empty state, and an error state that can be retried", async () => {
  let failing = true;
  open({
    [USERS]: () => (failing ? failure(500, "INTERNAL_ERROR", "boom") : okPage([])),
  });
  const { user: person } = renderApp("/platform-users");
  expect(await screen.findByRole("alert")).toBeTruthy();
  expect(screen.queryByText("boom")).toBeNull();
  failing = false;
  await person.click(screen.getByRole("button", { name: "Try again" }));
  expect(await screen.findByText("No platform users match")).toBeTruthy();
});

it("suspends an account with a reason, after a confirmation", async () => {
  const calls = open({
    "POST /api/v1/platform/users/user-2/suspend": ok(user({ status: "SUSPENDED" })),
  });
  const { user: person } = renderApp("/platform-users");
  const bea = await rowOf("Bea Admin");
  await person.click(bea.getByRole("button", { name: "Row actions" }));
  await person.click(await screen.findByRole("menuitem", { name: "Suspend account" }));

  const dialog = await screen.findByRole("alertdialog", { name: "Suspend this account?" });
  // A reason is required, and nothing was sent yet.
  await person.click(within(dialog).getByRole("button", { name: "Suspend account" }));
  expect(within(dialog).getByText("Choose a reason.")).toBeTruthy();
  expect(callsTo(calls, "POST /api/v1/platform/users/user-2/suspend")).toHaveLength(0);

  await person.selectOptions(within(dialog).getByLabelText("Reason"), "security_concern");
  await person.click(within(dialog).getByRole("button", { name: "Suspend account" }));
  await waitFor(() => expect(screen.queryByRole("alertdialog")).toBeNull());
  expect(callsTo(calls, "POST /api/v1/platform/users/user-2/suspend")[0]?.body).toEqual({
    reason_code: "security_concern",
  });
  expect(await screen.findByText("Account suspended")).toBeTruthy();
});

it("reactivates a suspended account", async () => {
  const calls = open({ "POST /api/v1/platform/users/user-3/reactivate": ok(user()) });
  const { user: person } = renderApp("/platform-users");
  const cy = await rowOf("Cy Admin");
  await person.click(cy.getByRole("button", { name: "Row actions" }));
  await person.click(await screen.findByRole("menuitem", { name: "Reactivate account" }));
  const dialog = await screen.findByRole("alertdialog");
  await person.selectOptions(within(dialog).getByLabelText("Reason"), "other");
  await person.click(within(dialog).getByRole("button", { name: "Reactivate account" }));
  await waitFor(() =>
    expect(callsTo(calls, "POST /api/v1/platform/users/user-3/reactivate")).toHaveLength(1),
  );
});

it("keeps the dialog open and explains a refusal", async () => {
  open({
    "POST /api/v1/platform/users/user-2/suspend": failure(403, "ESCALATION_DENIED", "x"),
  });
  const { user: person } = renderApp("/platform-users");
  const bea = await rowOf("Bea Admin");
  await person.click(bea.getByRole("button", { name: "Row actions" }));
  await person.click(await screen.findByRole("menuitem", { name: "Suspend account" }));
  const dialog = await screen.findByRole("alertdialog");
  await person.selectOptions(within(dialog).getByLabelText("Reason"), "other");
  await person.click(within(dialog).getByRole("button", { name: "Suspend account" }));
  expect(await screen.findByText(/holds more permissions than you do/)).toBeTruthy();
  expect(screen.getByRole("alertdialog")).toBeTruthy();
});

it("offers no suspend action for your own row", async () => {
  open();
  const { user: person } = renderApp("/platform-users");
  const mine = await rowOf("Ada Admin");
  await person.click(mine.getByRole("button", { name: "Row actions" }));
  expect(await screen.findByRole("menuitem", { name: "View details" })).toBeTruthy();
  expect(screen.queryByRole("menuitem", { name: /Suspend account|Reactivate account/ })).toBeNull();
});

it("offers no suspend action without user.update", async () => {
  open(
    {},
    ALL_PERMISSIONS.filter((code) => code !== "user.update"),
  );
  const { user: person } = renderApp("/platform-users");
  const bea = await rowOf("Bea Admin");
  await person.click(bea.getByRole("button", { name: "Row actions" }));
  expect(await screen.findByRole("menuitem", { name: "View details" })).toBeTruthy();
  expect(screen.queryByRole("menuitem", { name: "Suspend account" })).toBeNull();
});

// ------------------------------------------- invite --------------------------------------------

async function openInvite(person: ReturnType<typeof renderApp>["user"]) {
  await person.click(await screen.findByRole("button", { name: "Invite user" }));
  return screen.findByRole("dialog", { name: "Invite a platform user" });
}

it("validates the invitation inline before sending anything", async () => {
  const calls = open();
  const { user: person } = renderApp("/platform-users");
  const dialog = await openInvite(person);
  await person.click(within(dialog).getByRole("button", { name: "Send invitation" }));
  expect(within(dialog).getByText("Enter an email address.")).toBeTruthy();
  expect(within(dialog).getByText("Choose a role.")).toBeTruthy();
  await person.type(within(dialog).getByLabelText("Email address"), "not-an-email");
  await person.click(within(dialog).getByRole("button", { name: "Send invitation" }));
  expect(within(dialog).getByText("Enter a valid email address.")).toBeTruthy();
  expect(callsTo(calls, INVITE)).toHaveLength(0);
});

it("invites a platform user with an Idempotency-Key and the chosen role", async () => {
  const calls = open({ [INVITE]: ok(invitation({ email_queued: true })) });
  const { user: person } = renderApp("/platform-users");
  const dialog = await openInvite(person);
  await person.type(within(dialog).getByLabelText("Email address"), "  New.Hire@Example.test ");
  await chooseRole(person, dialog, "role-auditor");
  await person.click(within(dialog).getByRole("button", { name: "Send invitation" }));
  await waitFor(() => expect(callsTo(calls, INVITE)).toHaveLength(1));
  const call = callsTo(calls, INVITE)[0]!;
  expect(call.body).toEqual({
    scope: "platform",
    email: "New.Hire@Example.test",
    role_id: "role-auditor",
  });
  expect(call.headers["idempotency-key"]).toMatch(/^[0-9a-f-]{36}$/);
  expect(await screen.findByText("Invitation sent")).toBeTruthy();
  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
});

it("reuses the same Idempotency-Key when the same submission is retried", async () => {
  let attempt = 0;
  const calls = open({
    [INVITE]: () => {
      attempt += 1;
      return attempt === 1
        ? failure(500, "INTERNAL_ERROR", "boom")
        : ok(invitation({ email_queued: true }));
    },
  });
  const { user: person } = renderApp("/platform-users");
  const dialog = await openInvite(person);
  await person.type(within(dialog).getByLabelText("Email address"), "retry@example.test");
  await chooseRole(person, dialog, "role-desk");
  await person.click(within(dialog).getByRole("button", { name: "Send invitation" }));
  await within(dialog).findByRole("alert");
  await person.click(within(dialog).getByRole("button", { name: "Send invitation" }));
  await waitFor(() => expect(callsTo(calls, INVITE)).toHaveLength(2));
  const [first, second] = callsTo(calls, INVITE);
  expect(first?.headers["idempotency-key"]).toBe(second?.headers["idempotency-key"]);
});

it("explains why an invitation was refused", async () => {
  const cases: Array<[string, number, string, RegExp]> = [
    ["ESCALATION_DENIED", 403, "x", /permissions you hold yourself/],
    ["INVITATION_NOT_POSSIBLE", 409, "x", /cannot be created for this email/],
    ["INVITATION_ALREADY_PENDING", 409, "x", /already a pending invitation/],
  ];
  for (const [code, status, message, expected] of cases) {
    open({ [INVITE]: failure(status, code, message) });
    const view = renderApp("/platform-users");
    const dialog = await openInvite(view.user);
    await view.user.type(within(dialog).getByLabelText("Email address"), "someone@example.test");
    await chooseRole(view.user, dialog, "role-owner");
    await view.user.click(within(dialog).getByRole("button", { name: "Send invitation" }));
    expect(await within(dialog).findByText(expected)).toBeTruthy();
    view.unmount();
  }
});

it("shows a field error from the server's validation answer", async () => {
  open({
    [INVITE]: failure(422, "VALIDATION_ERROR", "Request validation failed", [
      { field: "email", location: "body", message: "Enter a valid email address" },
    ]),
  });
  const { user: person } = renderApp("/platform-users");
  const dialog = await openInvite(person);
  await person.type(within(dialog).getByLabelText("Email address"), "a@b.c");
  await chooseRole(person, dialog, "role-owner");
  await person.click(within(dialog).getByRole("button", { name: "Send invitation" }));
  expect(await within(dialog).findByText("Enter a valid email address")).toBeTruthy();
});

it("tells the inviter when the email could not be queued", async () => {
  open({ [INVITE]: ok(invitation({ email_queued: false })) });
  const { user: person } = renderApp("/platform-users");
  const dialog = await openInvite(person);
  await person.type(within(dialog).getByLabelText("Email address"), "queue@example.test");
  await chooseRole(person, dialog, "role-owner");
  await person.click(within(dialog).getByRole("button", { name: "Send invitation" }));
  expect(await screen.findByText(/could not be queued/)).toBeTruthy();
});

it("hides the invite button without invitation.create, and invitations without view_all", async () => {
  open({}, ["dashboard.view", "user.view_all"]);
  renderApp("/platform-users");
  await screen.findByText("Bea Admin");
  expect(screen.queryByRole("button", { name: "Invite user" })).toBeNull();
  expect(screen.queryByRole("link", { name: "Invitations" })).toBeNull();
});
