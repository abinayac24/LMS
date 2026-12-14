import { screen, waitFor, within } from "@testing-library/react";
import { expect, it } from "vitest";

import { ALL_PERMISSIONS, callsTo, failure, ok, okPage, stubSignedIn } from "@/test/api";
import { roleDetail } from "@/test/fixtures";
import { renderApp } from "@/test/render";

const DESK = "/api/v1/platform/roles/role-desk";

function open(
  extra: Record<string, Response | (() => Response)> = {},
  permissions = ALL_PERMISSIONS,
) {
  return stubSignedIn({ [`GET ${DESK}`]: ok(roleDetail()), ...extra }, permissions);
}

it("shows the role with its permissions grouped by resource", async () => {
  open();
  renderApp("/roles/role-desk");
  expect(await screen.findByRole("heading", { level: 1, name: "Support Desk" })).toBeTruthy();
  expect(screen.getByText("Answers staff questions")).toBeTruthy();
  expect(screen.getByText("Custom role")).toBeTruthy();
  expect(screen.getByRole("heading", { name: "User" })).toBeTruthy();
  expect(screen.getByText("user.view_all")).toBeTruthy();
  expect(screen.getByText("role.view_all")).toBeTruthy();
  expect(screen.getByRole("link", { name: "Edit role" })).toBeTruthy();
  expect(screen.getByRole("button", { name: "Delete role" })).toBeTruthy();
});

it("shows a system role as read-only, with no edit or delete", async () => {
  open({
    "GET /api/v1/platform/roles/role-auditor": ok(
      roleDetail({ id: "role-auditor", name: "Platform Auditor", is_system: true }),
    ),
  });
  renderApp("/roles/role-auditor");
  expect(await screen.findByText("System role")).toBeTruthy();
  expect(screen.getByText(/cannot be changed or deleted/)).toBeTruthy();
  expect(screen.queryByRole("link", { name: "Edit role" })).toBeNull();
  expect(screen.queryByRole("button", { name: "Delete role" })).toBeNull();
});

it("hides edit and delete without the permissions", async () => {
  open(
    {},
    ALL_PERMISSIONS.filter((code) => !["role.update", "role.delete"].includes(code)),
  );
  renderApp("/roles/role-desk");
  await screen.findByRole("heading", { level: 1, name: "Support Desk" });
  expect(screen.queryByRole("link", { name: "Edit role" })).toBeNull();
  expect(screen.queryByRole("button", { name: "Delete role" })).toBeNull();
});

it("says so when a role has no permissions", async () => {
  open({ [`GET ${DESK}`]: ok(roleDetail({ permissions: [], permission_count: 0 })) });
  renderApp("/roles/role-desk");
  expect(await screen.findByText("This role has no permissions yet.")).toBeTruthy();
});

it("deletes the role and returns to the list", async () => {
  const calls = open({
    [`DELETE ${DESK}`]: ok(null, "Role deleted"),
    "GET /api/v1/platform/roles": okPage([]),
  });
  const { user: person, router } = renderApp("/roles/role-desk");
  await person.click(await screen.findByRole("button", { name: "Delete role" }));
  const dialog = await screen.findByRole("alertdialog", { name: "Delete this role?" });
  await person.click(within(dialog).getByRole("button", { name: "Delete role" }));
  await waitFor(() => expect(callsTo(calls, `DELETE ${DESK}`)).toHaveLength(1));
  await waitFor(() => expect(router.state.location.pathname).toBe("/roles"));
});

it("explains why a role in use cannot be deleted", async () => {
  open({ [`DELETE ${DESK}`]: failure(409, "ROLE_IN_USE", "x") });
  const { user: person } = renderApp("/roles/role-desk");
  await person.click(await screen.findByRole("button", { name: "Delete role" }));
  const dialog = await screen.findByRole("alertdialog");
  await person.click(within(dialog).getByRole("button", { name: "Delete role" }));
  expect(await screen.findByText(/assigned to someone or offered/)).toBeTruthy();
});

it("shows an error with a retry when the role cannot be loaded", async () => {
  open({ [`GET ${DESK}`]: failure(404, "ROLE_NOT_FOUND", "Role not found") });
  renderApp("/roles/role-desk");
  expect(await screen.findByRole("alert")).toBeTruthy();
  expect(screen.getByRole("button", { name: "Try again" })).toBeTruthy();
});
