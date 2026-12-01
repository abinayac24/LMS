import { screen, waitFor, within } from "@testing-library/react";
import { expect, it } from "vitest";

import { ALL_PERMISSIONS, callsTo, failure, okPage, queryOf, stubSignedIn } from "@/test/api";
import { CATALOG, historyEvent } from "@/test/fixtures";
import { renderApp } from "@/test/render";

const PERMISSIONS = "GET /api/v1/platform/permissions";
const HISTORY = "GET /api/v1/platform/authorization-history";

// ----------------------------------------- catalog ---------------------------------------------

it("lists the permission catalog and filters it by resource on the server", async () => {
  const calls = stubSignedIn({ [PERMISSIONS]: okPage(CATALOG) });
  const { user: person } = renderApp("/permissions");
  expect(await screen.findByRole("heading", { level: 1, name: "Permission catalog" })).toBeTruthy();
  const table = await screen.findByRole("table", { name: "Permission catalog" });
  expect(within(table).getByText("role.create")).toBeTruthy();
  expect(within(table).getByText("user.update")).toBeTruthy();

  await person.selectOptions(await screen.findByLabelText("Resource"), "user");
  await waitFor(() =>
    expect(queryOf(callsTo(calls, PERMISSIONS).at(-1)!).get("resource")).toBe("user"),
  );
});

it("shows the forbidden page without role.view_all", async () => {
  const calls = stubSignedIn({ [PERMISSIONS]: okPage(CATALOG) }, ["dashboard.view"]);
  renderApp("/permissions");
  expect(
    await screen.findByRole("heading", { name: "You do not have access to this page" }),
  ).toBeTruthy();
  expect(callsTo(calls, PERMISSIONS)).toHaveLength(0);
});

// ----------------------------------------- history ---------------------------------------------

it("lists authorization events in words, newest first, with who did them", async () => {
  const calls = stubSignedIn({
    [HISTORY]: okPage([
      historyEvent(),
      historyEvent({
        id: "evt-2",
        action: "user.suspended",
        before_values: { status: "ACTIVE" },
        after_values: { status: "SUSPENDED" },
        actor_name: null,
        request_id: null,
      }),
      historyEvent({
        id: "evt-3",
        action: "session.revoked_all",
        after_values: { count: 3 },
      }),
    ]),
  });
  renderApp("/authorization-history");
  expect(
    await screen.findByRole("heading", { level: 1, name: "Authorization history" }),
  ).toBeTruthy();
  const table = await screen.findByRole("table", { name: "Authorization history" });
  expect(within(table).getByText("Permission added to a role")).toBeTruthy();
  expect(within(table).getByText("user.view_all")).toBeTruthy();
  expect(within(table).getByText("Account suspended")).toBeTruthy();
  expect(within(table).getByText("active → suspended")).toBeTruthy();
  expect(within(table).getByText("3 sessions")).toBeTruthy();
  expect(within(table).getByText("Unknown")).toBeTruthy();
  expect(within(table).getAllByText("Ada Admin").length).toBeGreaterThan(0);
  expect(Object.fromEntries(queryOf(callsTo(calls, HISTORY)[0]!))).toEqual({
    page: "1",
    page_size: "20",
    sort_by: "occurred_at",
    sort_order: "desc",
  });
});

it("filters the history by action on the server", async () => {
  const calls = stubSignedIn({ [HISTORY]: okPage([historyEvent()]) });
  const { user: person } = renderApp("/authorization-history");
  await screen.findByRole("table", { name: "Authorization history" });
  await person.selectOptions(await screen.findByLabelText("Action"), "role.created");
  await waitFor(() =>
    expect(queryOf(callsTo(calls, HISTORY).at(-1)!).get("action")).toBe("role.created"),
  );
});

it("shows an empty state and an error state with a retry", async () => {
  let failing = true;
  stubSignedIn({
    [HISTORY]: () => (failing ? failure(500, "INTERNAL_ERROR", "boom") : okPage([])),
  });
  const { user: person } = renderApp("/authorization-history");
  expect(await screen.findByRole("alert")).toBeTruthy();
  failing = false;
  await person.click(screen.getByRole("button", { name: "Try again" }));
  expect(await screen.findByText("Nothing recorded yet")).toBeTruthy();
});

it("needs audit_event.view_all, not just role permissions", async () => {
  const calls = stubSignedIn(
    { [HISTORY]: okPage([]) },
    ALL_PERMISSIONS.filter((code) => code !== "audit_event.view_all"),
  );
  renderApp("/authorization-history");
  expect(
    await screen.findByRole("heading", { name: "You do not have access to this page" }),
  ).toBeTruthy();
  expect(callsTo(calls, HISTORY)).toHaveLength(0);
});
