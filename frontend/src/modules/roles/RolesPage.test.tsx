import { screen, waitFor, within } from "@testing-library/react";
import { expect, it } from "vitest";

import { ALL_PERMISSIONS, callsTo, failure, ok, okPage, queryOf, stubSignedIn } from "@/test/api";
import { ROLES } from "@/test/fixtures";
import { renderApp } from "@/test/render";

const LIST = "GET /api/v1/platform/roles";
const DELETE_DESK = "DELETE /api/v1/platform/roles/role-desk";

function open(
  extra: Record<string, Response | (() => Response)> = {},
  permissions = ALL_PERMISSIONS,
) {
  return stubSignedIn({ [LIST]: okPage(ROLES), ...extra }, permissions);
}

async function rowOf(name: string) {
  const row = (await screen.findByRole("link", { name })).closest("tr");
  expect(row).toBeTruthy();
  return within(row as HTMLElement);
}

it("lists roles with their type, permission count and holders, by name", async () => {
  const calls = open();
  renderApp("/roles");
  expect(await screen.findByRole("heading", { level: 1, name: "Roles" })).toBeTruthy();
  const owner = await rowOf("Platform Owner");
  expect(owner.getByText("System")).toBeTruthy();
  expect(owner.getByText("69")).toBeTruthy();
  const desk = await rowOf("Support Desk");
  expect(desk.getByText("Custom")).toBeTruthy();
  expect(Object.fromEntries(queryOf(callsTo(calls, LIST)[0]!))).toEqual({
    page: "1",
    page_size: "20",
    sort_by: "name",
    sort_order: "asc",
  });
});

it("filters by type and searches on the server", async () => {
  const calls = open();
  const { user: person } = renderApp("/roles");
  await rowOf("Support Desk");
  await person.selectOptions(await screen.findByLabelText("Type"), "false");
  await waitFor(() => expect(queryOf(callsTo(calls, LIST).at(-1)!).get("is_system")).toBe("false"));
  await person.type(screen.getByLabelText("Search by name or code"), "desk");
  await person.click(screen.getByRole("button", { name: "Search" }));
  await waitFor(() => expect(queryOf(callsTo(calls, LIST).at(-1)!).get("q")).toBe("desk"));
});

it("offers create, catalog and history links only with the matching permissions", async () => {
  open();
  const first = renderApp("/roles");
  // The sidebar lists the same pages, so look inside the page itself.
  expect(await screen.findByRole("link", { name: "Create role" })).toBeTruthy();
  const page = within(screen.getByRole("main"));
  expect(page.getByRole("link", { name: "Permission catalog" })).toBeTruthy();
  expect(page.getByRole("link", { name: "Authorization history" })).toBeTruthy();
  first.unmount();

  open(
    {},
    ALL_PERMISSIONS.filter((code) => !["role.create", "audit_event.view_all"].includes(code)),
  );
  renderApp("/roles");
  await rowOf("Support Desk");
  expect(screen.queryByRole("link", { name: "Create role" })).toBeNull();
  expect(
    within(screen.getByRole("main")).queryByRole("link", { name: "Authorization history" }),
  ).toBeNull();
});

it("shows edit and delete only for custom roles, and only with the permission", async () => {
  open();
  const { user: person } = renderApp("/roles");
  const owner = await rowOf("Platform Owner");
  await person.click(owner.getByRole("button", { name: "Row actions" }));
  expect(await screen.findByRole("menuitem", { name: "View details" })).toBeTruthy();
  expect(screen.queryByRole("menuitem", { name: "Edit role" })).toBeNull();
  expect(screen.queryByRole("menuitem", { name: "Delete role" })).toBeNull();
  await person.keyboard("{Escape}");

  const desk = await rowOf("Support Desk");
  await person.click(desk.getByRole("button", { name: "Row actions" }));
  expect(await screen.findByRole("menuitem", { name: "Edit role" })).toBeTruthy();
  expect(screen.getByRole("menuitem", { name: "Delete role" })).toBeTruthy();
});

it("hides edit and delete without role.update and role.delete", async () => {
  open(
    {},
    ALL_PERMISSIONS.filter((code) => !["role.update", "role.delete"].includes(code)),
  );
  const { user: person } = renderApp("/roles");
  const desk = await rowOf("Support Desk");
  await person.click(desk.getByRole("button", { name: "Row actions" }));
  expect(await screen.findByRole("menuitem", { name: "View details" })).toBeTruthy();
  expect(screen.queryByRole("menuitem", { name: "Edit role" })).toBeNull();
  expect(screen.queryByRole("menuitem", { name: "Delete role" })).toBeNull();
});

it("deletes a custom role after a confirmation", async () => {
  const calls = open({ [DELETE_DESK]: ok(null, "Role deleted") });
  const { user: person } = renderApp("/roles");
  const desk = await rowOf("Support Desk");
  await person.click(desk.getByRole("button", { name: "Row actions" }));
  await person.click(await screen.findByRole("menuitem", { name: "Delete role" }));
  const dialog = await screen.findByRole("alertdialog", { name: "Delete this role?" });
  expect(callsTo(calls, DELETE_DESK)).toHaveLength(0);
  await person.click(within(dialog).getByRole("button", { name: "Delete role" }));
  await waitFor(() => expect(callsTo(calls, DELETE_DESK)).toHaveLength(1));
  await waitFor(() => expect(screen.queryByRole("alertdialog")).toBeNull());
  expect(await screen.findByText("Role deleted")).toBeTruthy();
});

it("keeps the dialog open and explains why a role in use cannot be deleted", async () => {
  open({ [DELETE_DESK]: failure(409, "ROLE_IN_USE", "x") });
  const { user: person } = renderApp("/roles");
  const desk = await rowOf("Support Desk");
  await person.click(desk.getByRole("button", { name: "Row actions" }));
  await person.click(await screen.findByRole("menuitem", { name: "Delete role" }));
  const dialog = await screen.findByRole("alertdialog");
  await person.click(within(dialog).getByRole("button", { name: "Delete role" }));
  expect(await screen.findByText(/assigned to someone or offered/)).toBeTruthy();
  expect(screen.getByRole("alertdialog")).toBeTruthy();
});

it("shows an empty state and an error state with a retry", async () => {
  let failing = true;
  open({ [LIST]: () => (failing ? failure(500, "INTERNAL_ERROR", "boom") : okPage([])) });
  const { user: person } = renderApp("/roles");
  expect(await screen.findByRole("alert")).toBeTruthy();
  failing = false;
  await person.click(screen.getByRole("button", { name: "Try again" }));
  expect(await screen.findByText("No roles match")).toBeTruthy();
});

it("shows the forbidden page and requests nothing without role.view_all", async () => {
  const calls = open({}, ["dashboard.view", "audit_event.view_all"]);
  renderApp("/roles");
  expect(
    await screen.findByRole("heading", { name: "You do not have access to this page" }),
  ).toBeTruthy();
  expect(callsTo(calls, LIST)).toHaveLength(0);
});
