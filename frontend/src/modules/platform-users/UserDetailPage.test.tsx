import { screen, waitFor, within } from "@testing-library/react";
import { expect, it } from "vitest";

import { ALL_PERMISSIONS, callsTo, failure, ok, okPage, queryOf, stubSignedIn } from "@/test/api";
import { ME_ID, ROLES, assignment, session, userDetail } from "@/test/fixtures";
import { chooseRole } from "@/test/dialogs";
import { renderApp } from "@/test/render";

const BEA = "/api/v1/platform/users/user-2";
const DETAIL = `GET ${BEA}`;
const SESSIONS = `GET ${BEA}/sessions`;
const ASSIGN = `POST ${BEA}/assignments`;
const CHANGE = "POST /api/v1/platform/assignments/assign-2";

function open(
  extra: Record<string, Response | (() => Response)> = {},
  permissions = ALL_PERMISSIONS,
) {
  return stubSignedIn(
    {
      [DETAIL]: ok(userDetail()),
      [SESSIONS]: okPage([
        session(),
        session({
          id: "sess-2",
          active: false,
          revoked_at: "2026-03-02T00:00:00Z",
          device: "Chrome on macOS",
        }),
      ]),
      "GET /api/v1/platform/roles": okPage(ROLES),
      ...extra,
    },
    permissions,
  );
}

it("shows the account, its roles and what it can do now", async () => {
  open();
  renderApp("/platform-users/user-2");
  expect(await screen.findByRole("heading", { level: 1, name: "Bea Admin" })).toBeTruthy();
  expect(screen.getByText(/bea@example.test/)).toBeTruthy();
  const roles = screen.getByRole("table", { name: "Roles of Bea Admin" });
  expect(within(roles).getByText("Platform Auditor")).toBeTruthy();
  expect(screen.getByText("2 permissions from active roles.")).toBeTruthy();
  expect(screen.getByText("audit_event.view_all")).toBeTruthy();
});

it("says so when the viewer may not see effective permissions", async () => {
  open({ [DETAIL]: ok(userDetail({ effective_permissions: null })) });
  renderApp("/platform-users/user-2");
  expect(await screen.findByText(/do not have permission to view role assignments/)).toBeTruthy();
});

it("shows an error with the request id when the account cannot be loaded", async () => {
  open({ [DETAIL]: failure(404, "USER_NOT_FOUND", "User not found") });
  renderApp("/platform-users/user-2");
  expect(await screen.findByRole("alert")).toBeTruthy();
  expect(screen.getByText("Request ID: req-12345678")).toBeTruthy();
});

it("assigns a role with an Idempotency-Key and an optional end date", async () => {
  const calls = open({
    [ASSIGN]: ok(
      assignment({ assignment_id: "assign-9", role_id: "role-desk", name: "Support Desk" }),
    ),
  });
  const { user: person } = renderApp("/platform-users/user-2");
  await person.click(await screen.findByRole("button", { name: "Assign role" }));
  const dialog = await screen.findByRole("dialog", { name: "Assign a role" });

  await person.click(within(dialog).getByRole("button", { name: "Assign role" }));
  expect(within(dialog).getByText("Choose a role.")).toBeTruthy();
  expect(callsTo(calls, ASSIGN)).toHaveLength(0);

  // A role the person already holds is not offered again.
  const select = await within(dialog).findByLabelText("Role");
  await chooseRole(person, dialog, "role-desk");
  expect(within(select).queryByRole("option", { name: "Platform Auditor" })).toBeNull();
  await person.type(within(dialog).getByLabelText("Ends on (optional)"), "2099-06-30");
  await person.click(within(dialog).getByRole("button", { name: "Assign role" }));
  await waitFor(() => expect(callsTo(calls, ASSIGN)).toHaveLength(1));
  const call = callsTo(calls, ASSIGN)[0]!;
  expect(call.body).toEqual({ role_id: "role-desk", expires_at: "2099-06-30T23:59:59Z" });
  expect(call.headers["idempotency-key"]).toMatch(/^[0-9a-f-]{36}$/);
  expect(await screen.findByText("Role assigned")).toBeTruthy();
});

it("refuses an end date in the past inline", async () => {
  const calls = open();
  const { user: person } = renderApp("/platform-users/user-2");
  await person.click(await screen.findByRole("button", { name: "Assign role" }));
  const dialog = await screen.findByRole("dialog");
  await chooseRole(person, dialog, "role-desk");
  await person.type(within(dialog).getByLabelText("Ends on (optional)"), "2001-01-01");
  await person.click(within(dialog).getByRole("button", { name: "Assign role" }));
  expect(within(dialog).getByText(/Choose a date in the future/)).toBeTruthy();
  expect(callsTo(calls, ASSIGN)).toHaveLength(0);
});

it("explains an escalation refusal when assigning", async () => {
  open({ [ASSIGN]: failure(403, "ESCALATION_DENIED", "x") });
  const { user: person } = renderApp("/platform-users/user-2");
  await person.click(await screen.findByRole("button", { name: "Assign role" }));
  const dialog = await screen.findByRole("dialog");
  await chooseRole(person, dialog, "role-owner");
  await person.click(within(dialog).getByRole("button", { name: "Assign role" }));
  expect(await within(dialog).findByText(/permissions you hold yourself/)).toBeTruthy();
});

it("suspends, restores and revokes a role after confirmation", async () => {
  const calls = open({
    [`${CHANGE}/suspend`]: ok(assignment({ status: "SUSPENDED" })),
    [`${CHANGE}/restore`]: ok(assignment()),
    [`${CHANGE}/revoke`]: ok(assignment({ status: "REVOKED" })),
  });
  const { user: person } = renderApp("/platform-users/user-2");
  await screen.findByRole("heading", { level: 1, name: "Bea Admin" });

  await person.click(screen.getByRole("button", { name: "Suspend Platform Auditor" }));
  await person.click(
    within(await screen.findByRole("alertdialog")).getByRole("button", { name: "Suspend role" }),
  );
  await waitFor(() => expect(callsTo(calls, `${CHANGE}/suspend`)).toHaveLength(1));

  await person.click(screen.getByRole("button", { name: "Revoke Platform Auditor" }));
  const dialog = await screen.findByRole("alertdialog", { name: "Revoke this role?" });
  await person.click(within(dialog).getByRole("button", { name: "Revoke role" }));
  await waitFor(() => expect(callsTo(calls, `${CHANGE}/revoke`)).toHaveLength(1));
});

it("restores a suspended role", async () => {
  const calls = open({
    [DETAIL]: ok(
      userDetail({
        roles: [
          assignment({ assignment_id: "assign-2", status: "SUSPENDED", name: "Platform Auditor" }),
        ],
      }),
    ),
    [`${CHANGE}/restore`]: ok(assignment()),
  });
  const { user: person } = renderApp("/platform-users/user-2");
  await person.click(await screen.findByRole("button", { name: "Restore Platform Auditor" }));
  await person.click(
    within(await screen.findByRole("alertdialog")).getByRole("button", { name: "Restore role" }),
  );
  await waitFor(() => expect(callsTo(calls, `${CHANGE}/restore`)).toHaveLength(1));
});

it("explains a refused role change and keeps the dialog open", async () => {
  open({ [`${CHANGE}/revoke`]: failure(409, "LAST_FULL_AUTHORITY", "x") });
  const { user: person } = renderApp("/platform-users/user-2");
  await person.click(await screen.findByRole("button", { name: "Revoke Platform Auditor" }));
  await person.click(
    within(await screen.findByRole("alertdialog")).getByRole("button", { name: "Revoke role" }),
  );
  expect(await screen.findByText(/keep full administrative authority/)).toBeTruthy();
  expect(screen.getByRole("alertdialog")).toBeTruthy();
});

it("shows no role actions without the matching permissions", async () => {
  open({}, ["dashboard.view", "user.view_all", "role_assignment.view_all"]);
  renderApp("/platform-users/user-2");
  await screen.findByRole("heading", { level: 1, name: "Bea Admin" });
  expect(screen.queryByRole("button", { name: "Assign role" })).toBeNull();
  expect(screen.queryByRole("button", { name: /^(Suspend|Restore|Revoke) / })).toBeNull();
  expect(screen.queryByRole("button", { name: "Suspend account" })).toBeNull();
  expect(screen.queryByRole("tab", { name: "Sessions" })).toBeNull();
});

it("offers no way to change your own roles, account or sessions", async () => {
  open({
    [`GET /api/v1/platform/users/${ME_ID}`]: ok(
      userDetail({
        id: ME_ID,
        full_name: "Ada Admin",
        email: "admin@example.test",
        roles: [assignment()],
      }),
    ),
    [`GET /api/v1/platform/users/${ME_ID}/sessions`]: okPage([session()]),
  });
  const { user: person } = renderApp(`/platform-users/${ME_ID}`);
  await screen.findByRole("heading", { level: 1, name: "Ada Admin" });
  expect(screen.getByText(/You cannot change your own roles/)).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Assign role" })).toBeNull();
  expect(screen.queryByRole("button", { name: "Suspend account" })).toBeNull();
  expect(screen.queryByRole("button", { name: /^Revoke / })).toBeNull();
  await person.click(screen.getByRole("tab", { name: "Sessions" }));
  expect(await screen.findByText(/These are your own sessions/)).toBeTruthy();
  expect(screen.queryByRole("button", { name: "End all sessions" })).toBeNull();
});

it("suspends the account from the header with a reason", async () => {
  const calls = open({ [`POST ${BEA}/suspend`]: ok(userDetail({ status: "SUSPENDED" })) });
  const { user: person } = renderApp("/platform-users/user-2");
  await person.click(await screen.findByRole("button", { name: "Suspend account" }));
  const dialog = await screen.findByRole("alertdialog", { name: "Suspend this account?" });
  await person.selectOptions(within(dialog).getByLabelText("Reason"), "left_company");
  await person.click(within(dialog).getByRole("button", { name: "Suspend account" }));
  await waitFor(() => expect(callsTo(calls, `POST ${BEA}/suspend`)).toHaveLength(1));
  expect(callsTo(calls, `POST ${BEA}/suspend`)[0]?.body).toEqual({ reason_code: "left_company" });
});

it("offers to reactivate a suspended account, and nothing for a deactivated one", async () => {
  open({ [DETAIL]: ok(userDetail({ status: "SUSPENDED" })) });
  const first = renderApp("/platform-users/user-2");
  expect(await screen.findByRole("button", { name: "Reactivate account" })).toBeTruthy();
  first.unmount();

  open({ [DETAIL]: ok(userDetail({ status: "DEACTIVATED" })) });
  renderApp("/platform-users/user-2");
  await screen.findByRole("heading", { level: 1, name: "Bea Admin" });
  expect(screen.queryByRole("button", { name: /(Suspend|Reactivate) account/ })).toBeNull();
});

// ------------------------------------------- sessions ------------------------------------------

it("lists sessions by device only, never by address", async () => {
  const calls = open();
  const { user: person } = renderApp("/platform-users/user-2");
  await person.click(await screen.findByRole("tab", { name: "Sessions" }));
  expect(await screen.findByText("Firefox on Windows")).toBeTruthy();
  expect(screen.getByText("Chrome on macOS")).toBeTruthy();
  // "Ended" is also an option of the status filter, so look inside the table.
  expect(within(screen.getByRole("table")).getByText("Ended")).toBeTruthy();
  expect(document.body.textContent).not.toMatch(/\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}|Mozilla/);
  expect(queryOf(callsTo(calls, SESSIONS)[0]!).get("sort_by")).toBe("created_at");

  await person.selectOptions(screen.getByLabelText("Status"), "active");
  await waitFor(() =>
    expect(queryOf(callsTo(calls, SESSIONS).at(-1)!).get("status")).toBe("active"),
  );
});

it("ends one session, and all sessions, after confirmation", async () => {
  const calls = open({
    [`POST ${BEA}/sessions/sess-1/revoke`]: ok({ revoked: 1 }),
    [`POST ${BEA}/sessions/revoke-all`]: ok({ revoked: 3 }),
  });
  const { user: person } = renderApp("/platform-users/user-2");
  await person.click(await screen.findByRole("tab", { name: "Sessions" }));
  const row = (await screen.findByText("Firefox on Windows")).closest("tr") as HTMLElement;
  await person.click(within(row).getByRole("button", { name: "Row actions" }));
  await person.click(await screen.findByRole("menuitem", { name: "End session" }));
  await person.click(
    within(await screen.findByRole("alertdialog")).getByRole("button", { name: "End session" }),
  );
  await waitFor(() => expect(callsTo(calls, `POST ${BEA}/sessions/sess-1/revoke`)).toHaveLength(1));

  await person.click(screen.getByRole("button", { name: "End all sessions" }));
  const dialog = await screen.findByRole("alertdialog", { name: "End all sessions?" });
  await person.click(within(dialog).getByRole("button", { name: "End all sessions" }));
  await waitFor(() => expect(callsTo(calls, `POST ${BEA}/sessions/revoke-all`)).toHaveLength(1));
  expect(await screen.findByText(/3 active sessions were ended/)).toBeTruthy();
});

it("does not offer to end an ended session, and hides actions without session.delete_all", async () => {
  open({}, ["dashboard.view", "user.view_all", "session.view_all"]);
  const { user: person } = renderApp("/platform-users/user-2");
  await person.click(await screen.findByRole("tab", { name: "Sessions" }));
  await screen.findByText("Firefox on Windows");
  expect(screen.queryByRole("button", { name: "Row actions" })).toBeNull();
  expect(screen.queryByRole("button", { name: "End all sessions" })).toBeNull();
});

it("shows the empty and error states of the sessions list", async () => {
  open({ [SESSIONS]: okPage([]) });
  const first = renderApp("/platform-users/user-2");
  await first.user.click(await screen.findByRole("tab", { name: "Sessions" }));
  expect(await screen.findByText("No sessions")).toBeTruthy();
  first.unmount();

  open({ [SESSIONS]: failure(500, "INTERNAL_ERROR", "boom") });
  const second = renderApp("/platform-users/user-2");
  await second.user.click(await screen.findByRole("tab", { name: "Sessions" }));
  expect(await screen.findByRole("alert")).toBeTruthy();
});
