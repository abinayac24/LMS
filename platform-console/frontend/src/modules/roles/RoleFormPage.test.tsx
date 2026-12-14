import { screen, waitFor, within } from "@testing-library/react";
import { expect, it } from "vitest";

import { ALL_PERMISSIONS, callsTo, failure, ok, okPage, stubSignedIn } from "@/test/api";
import { CATALOG, roleDetail } from "@/test/fixtures";
import { renderApp } from "@/test/render";

const CATALOG_ROUTE = "GET /api/v1/platform/permissions";
const CREATE = "POST /api/v1/platform/roles";
const DESK = "/api/v1/platform/roles/role-desk";

function open(
  extra: Record<string, Response | (() => Response)> = {},
  permissions = ALL_PERMISSIONS,
) {
  return stubSignedIn({ [CATALOG_ROUTE]: okPage(CATALOG), ...extra }, permissions);
}

async function checklist(name: string) {
  return within(await screen.findByRole("group", { name }));
}

it("validates the new role inline and sends nothing", async () => {
  const calls = open();
  const { user: person } = renderApp("/roles/new");
  await screen.findByRole("heading", { name: "Create a role" });
  await person.click(screen.getByRole("button", { name: "Create role" }));
  expect(screen.getByText(/Use 2 to 64 characters/)).toBeTruthy();
  expect(screen.getByText("Enter a name.")).toBeTruthy();
  await person.type(screen.getByLabelText("Code"), "Bad Code");
  await person.type(screen.getByLabelText("Name"), "Support lead");
  await person.click(screen.getByRole("button", { name: "Create role" }));
  expect(screen.getByText(/Use 2 to 64 characters/)).toBeTruthy();
  expect(callsTo(calls, CREATE)).toHaveLength(0);
});

it("creates a role with the chosen permissions and an Idempotency-Key", async () => {
  const calls = open({
    [CREATE]: ok(roleDetail({ id: "role-new", name: "Support lead", code: "support_lead" })),
    "GET /api/v1/platform/roles/role-new": ok(
      roleDetail({ id: "role-new", name: "Support lead", code: "support_lead" }),
    ),
  });
  const { user: person, router } = renderApp("/roles/new");
  await screen.findByRole("heading", { name: "Create a role" });
  await person.type(screen.getByLabelText("Code"), "support_lead");
  await person.type(screen.getByLabelText("Name"), "  Support lead ");
  await person.type(screen.getByLabelText("Description"), "Reads accounts");
  const userGroup = await checklist("User");
  await person.click(userGroup.getByLabelText("view all"));
  const roleGroup = await checklist("Role");
  await person.click(roleGroup.getByLabelText("view all"));
  await person.click(screen.getByRole("button", { name: "Create role" }));

  await waitFor(() => expect(callsTo(calls, CREATE)).toHaveLength(1));
  const call = callsTo(calls, CREATE)[0]!;
  expect(call.body).toEqual({
    code: "support_lead",
    name: "Support lead",
    description: "Reads accounts",
    permission_codes: ["role.view_all", "user.view_all"],
  });
  expect(call.headers["idempotency-key"]).toMatch(/^[0-9a-f-]{36}$/);
  await waitFor(() => expect(router.state.location.pathname).toBe("/roles/role-new"));
  expect(await screen.findByText("Role created")).toBeTruthy();
});

it("shows permissions you do not hold as disabled, with the reason", async () => {
  open(
    {},
    ALL_PERMISSIONS.filter((code) => code !== "user.update"),
  );
  renderApp("/roles/new");
  const userGroup = await checklist("User");
  const update = userGroup.getByLabelText("update") as HTMLInputElement;
  expect(update.disabled).toBe(true);
  expect(userGroup.getByText(/You do not hold this permission/)).toBeTruthy();
  expect((userGroup.getByLabelText("view all") as HTMLInputElement).disabled).toBe(false);
});

it("reuses the same Idempotency-Key when the same submission is retried", async () => {
  let attempt = 0;
  const calls = open({
    [CREATE]: () => {
      attempt += 1;
      return attempt === 1 ? failure(500, "INTERNAL_ERROR", "boom") : ok(roleDetail());
    },
    [`GET ${DESK}`]: ok(roleDetail()),
  });
  const { user: person } = renderApp("/roles/new");
  await screen.findByRole("heading", { name: "Create a role" });
  await person.type(screen.getByLabelText("Code"), "support_desk");
  await person.type(screen.getByLabelText("Name"), "Support Desk");
  await person.click(screen.getByRole("button", { name: "Create role" }));
  await screen.findByRole("alert");
  await person.click(screen.getByRole("button", { name: "Create role" }));
  await waitFor(() => expect(callsTo(calls, CREATE)).toHaveLength(2));
  const [first, second] = callsTo(calls, CREATE);
  expect(first?.headers["idempotency-key"]).toBe(second?.headers["idempotency-key"]);
});

it("explains why the server refused the role", async () => {
  const cases: Array<[string, number, RegExp]> = [
    ["ROLE_CODE_TAKEN", 409, /code already exists/],
    ["ESCALATION_DENIED", 403, /exceed your own permissions/],
    ["UNKNOWN_PERMISSION", 422, /no longer exists/],
  ];
  for (const [code, status, message] of cases) {
    open({ [CREATE]: failure(status, code, "x") });
    const { user: person, unmount } = renderApp("/roles/new");
    await screen.findByRole("heading", { name: "Create a role" });
    await person.type(screen.getByLabelText("Code"), "support_lead");
    await person.type(screen.getByLabelText("Name"), "Lead");
    await person.click(screen.getByRole("button", { name: "Create role" }));
    expect(await screen.findByText(message)).toBeTruthy();
    unmount();
  }
});

it("shows the forbidden page without role.create and fetches nothing", async () => {
  const calls = open(
    {},
    ALL_PERMISSIONS.filter((code) => code !== "role.create"),
  );
  renderApp("/roles/new");
  expect(
    await screen.findByRole("heading", { name: "You do not have access to this page" }),
  ).toBeTruthy();
  expect(callsTo(calls, CATALOG_ROUTE)).toHaveLength(0);
});

// ------------------------------------------- edit ----------------------------------------------

it("edits a role: the name first, then the permissions, with the new version", async () => {
  const calls = open({
    [`GET ${DESK}`]: ok(roleDetail()),
    [`PATCH ${DESK}`]: ok(roleDetail({ name: "Desk lead", version: 2 })),
    [`PUT ${DESK}/permissions`]: ok(
      roleDetail({ name: "Desk lead", version: 3, permissions: ["user.view_all", "user.update"] }),
    ),
  });
  const { user: person, router } = renderApp("/roles/role-desk/edit");
  const name = (await screen.findByLabelText("Name")) as HTMLInputElement;
  expect(name.value).toBe("Support Desk");
  expect((await checklist("User")).getByLabelText("view all")).toHaveProperty("checked", true);
  await person.clear(name);
  await person.type(name, "Desk lead");
  await person.click((await checklist("Role")).getByLabelText("view all")); // remove
  await person.click((await checklist("User")).getByLabelText("update")); // add
  await person.click(screen.getByRole("button", { name: "Save changes" }));

  await waitFor(() => expect(callsTo(calls, `PUT ${DESK}/permissions`)).toHaveLength(1));
  expect(callsTo(calls, `PATCH ${DESK}`)[0]?.body).toEqual({
    name: "Desk lead",
    description: "Answers staff questions",
    version: 1,
  });
  expect(callsTo(calls, `PUT ${DESK}/permissions`)[0]?.body).toEqual({
    permission_codes: ["user.update", "user.view_all"],
    version: 2,
  });
  await waitFor(() => expect(router.state.location.pathname).toBe("/roles/role-desk"));
});

it("sends only what changed", async () => {
  const calls = open({
    [`GET ${DESK}`]: ok(roleDetail()),
    [`PUT ${DESK}/permissions`]: ok(roleDetail({ version: 2 })),
  });
  const { user: person } = renderApp("/roles/role-desk/edit");
  await screen.findByLabelText("Name");
  await person.click((await checklist("User")).getByLabelText("update"));
  await person.click(screen.getByRole("button", { name: "Save changes" }));
  await waitFor(() => expect(callsTo(calls, `PUT ${DESK}/permissions`)).toHaveLength(1));
  expect(callsTo(calls, `PATCH ${DESK}`)).toHaveLength(0);
});

it("explains a version conflict", async () => {
  open({
    [`GET ${DESK}`]: ok(roleDetail()),
    [`PATCH ${DESK}`]: failure(409, "VERSION_CONFLICT", "x"),
  });
  const { user: person } = renderApp("/roles/role-desk/edit");
  const name = await screen.findByLabelText("Name");
  await person.type(name, " 2");
  await person.click(screen.getByRole("button", { name: "Save changes" }));
  expect(await screen.findByText(/Someone else changed this role/)).toBeTruthy();
});

it("does not offer to edit a system role", async () => {
  open({
    [`GET /api/v1/platform/roles/role-auditor`]: ok(
      roleDetail({ id: "role-auditor", is_system: true }),
    ),
  });
  renderApp("/roles/role-auditor/edit");
  expect(await screen.findByText("System roles cannot be changed.")).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Save changes" })).toBeNull();
});
