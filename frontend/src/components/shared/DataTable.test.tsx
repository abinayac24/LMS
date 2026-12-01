import { screen, waitFor, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";

import { ApiError } from "@/api/client";
import type { Page } from "@/api/client";
import type { QueryParams } from "@/api/platform";
import { DataTable } from "@/components/shared/DataTable";
import { renderAt } from "@/test/render";

interface Row {
  id: string;
  name: string;
  status: string;
}

const ROWS: Row[] = [
  { id: "1", name: "Alpha", status: "ACTIVE" },
  { id: "2", name: "Bravo", status: "SUSPENDED" },
];

function pageOf(items: Row[], page = 1, total = items.length): Page<Row> {
  return {
    items,
    meta: { page, page_size: 20, total, total_pages: Math.max(1, Math.ceil(total / 20)) },
  };
}

function table(
  fetchPage: (params: QueryParams) => Promise<Page<Row>>,
  extra: { onAction?: () => void } = {},
) {
  return (
    <DataTable<Row>
      queryKey={["test-rows"]}
      fetchPage={fetchPage}
      caption="Test rows"
      rowKey={(row) => row.id}
      defaultSort={{ field: "name", order: "asc" }}
      emptyTitle="Nothing here"
      emptyDescription="Create one to start."
      search={{ param: "q", label: "Search rows", minLength: 2 }}
      filters={[
        {
          param: "status",
          label: "Status",
          options: [
            { value: "ACTIVE", label: "Active" },
            { value: "SUSPENDED", label: "Suspended" },
          ],
        },
      ]}
      columns={[
        { id: "name", header: "Name", sortField: "name", cell: (row) => row.name },
        { id: "status", header: "Status", sortField: "status", cell: (row) => row.status },
      ]}
      rowActions={(row) => [
        { label: `Suspend ${row.name}`, onSelect: extra.onAction ?? (() => {}) },
      ]}
    />
  );
}

it("shows a loading state, then the rows", async () => {
  let release: (value: Page<Row>) => void = () => {};
  const fetchPage = vi.fn(() => new Promise<Page<Row>>((resolve) => (release = resolve)));
  renderAt("/", table(fetchPage));
  expect(screen.getByRole("status")).toBeTruthy();
  release(pageOf(ROWS));
  expect(await screen.findByRole("table", { name: "Test rows" })).toBeTruthy();
  expect(screen.getByText("Alpha")).toBeTruthy();
  expect(screen.getByText("2 results · Page 1 of 1")).toBeTruthy();
});

it("sends the default sort, page and size to the server", async () => {
  const fetchPage = vi.fn(async () => pageOf(ROWS));
  renderAt("/", table(fetchPage));
  await screen.findByRole("table");
  expect(fetchPage).toHaveBeenCalledWith({
    page: 1,
    page_size: 20,
    sort_by: "name",
    sort_order: "asc",
    status: undefined,
  });
});

it("shows an empty state with its explanation", async () => {
  renderAt(
    "/",
    table(async () => pageOf([])),
  );
  expect(await screen.findByText("Nothing here")).toBeTruthy();
  expect(screen.getByText("Create one to start.")).toBeTruthy();
  expect(screen.queryByRole("table")).toBeNull();
});

it("shows an error state with the request id and retries on request", async () => {
  let calls = 0;
  const fetchPage = vi.fn(async () => {
    calls += 1;
    if (calls === 1) {
      throw new ApiError(500, "INTERNAL_ERROR", "boom", [], "req-abcdef12");
    }
    return pageOf(ROWS);
  });
  const { user } = renderAt("/", table(fetchPage));
  expect(await screen.findByRole("alert")).toBeTruthy();
  expect(screen.getByText("Request ID: req-abcdef12")).toBeTruthy();
  // The server's own message is not shown, only a safe sentence.
  expect(screen.queryByText("boom")).toBeNull();
  await user.click(screen.getByRole("button", { name: "Try again" }));
  expect(await screen.findByText("Alpha")).toBeTruthy();
});

it("sorts on the server when a sortable header is clicked, and keeps it in the URL", async () => {
  const fetchPage = vi.fn(async () => pageOf(ROWS));
  const { user, router } = renderAt("/", table(fetchPage));
  await screen.findByRole("table");
  const header = screen.getByRole("columnheader", { name: /Name/ });
  expect(header.getAttribute("aria-sort")).toBe("ascending");
  await user.click(within(header).getByRole("button"));
  await waitFor(() => expect(router.state.location.search).toContain("sort_order=desc"));
  expect(router.state.location.search).toContain("sort_by=name");
  await waitFor(() =>
    expect(fetchPage).toHaveBeenLastCalledWith(
      expect.objectContaining({ sort_by: "name", sort_order: "desc" }),
    ),
  );
  await user.click(
    within(screen.getByRole("columnheader", { name: /Status/ })).getByRole("button"),
  );
  await waitFor(() =>
    expect(fetchPage).toHaveBeenLastCalledWith(
      expect.objectContaining({ sort_by: "status", sort_order: "asc" }),
    ),
  );
});

it("filters on the server and returns to page 1", async () => {
  const fetchPage = vi.fn(async () => pageOf(ROWS));
  const { user, router } = renderAt("/?page=3", table(fetchPage));
  await screen.findByRole("table");
  await user.selectOptions(screen.getByLabelText("Status"), "SUSPENDED");
  await waitFor(() =>
    expect(fetchPage).toHaveBeenLastCalledWith(
      expect.objectContaining({ status: "SUSPENDED", page: 1 }),
    ),
  );
  expect(router.state.location.search).toContain("status=SUSPENDED");
  expect(router.state.location.search).not.toContain("page=3");
});

it("searches on the server, and refuses a too-short term inline", async () => {
  const fetchPage = vi.fn(async () => pageOf(ROWS));
  const { user, router } = renderAt("/", table(fetchPage));
  await screen.findByRole("table");
  const callsBefore = fetchPage.mock.calls.length;
  await user.type(screen.getByLabelText("Search rows"), "a");
  await user.click(screen.getByRole("button", { name: "Search" }));
  expect(screen.getByText("Enter at least 2 characters.")).toBeTruthy();
  expect(fetchPage.mock.calls.length).toBe(callsBefore);

  await user.type(screen.getByLabelText("Search rows"), "lpha");
  await user.click(screen.getByRole("button", { name: "Search" }));
  await waitFor(() =>
    expect(fetchPage).toHaveBeenLastCalledWith(expect.objectContaining({ q: "alpha" })),
  );
  expect(router.state.location.search).toContain("q=alpha");
});

it("pages through results with Previous and Next, disabled at the ends", async () => {
  const fetchPage = vi.fn(async (params: QueryParams) => pageOf(ROWS, Number(params["page"]), 45));
  const { user, router } = renderAt("/", table(fetchPage));
  await screen.findByText("45 results · Page 1 of 3");
  expect((screen.getByRole("button", { name: /Previous/ }) as HTMLButtonElement).disabled).toBe(
    true,
  );
  await user.click(screen.getByRole("button", { name: /Next/ }));
  await screen.findByText("45 results · Page 2 of 3");
  expect(router.state.location.search).toContain("page=2");
  await user.click(screen.getByRole("button", { name: /Next/ }));
  await screen.findByText("45 results · Page 3 of 3");
  expect((screen.getByRole("button", { name: /Next/ }) as HTMLButtonElement).disabled).toBe(true);
});

it("restores its view from the URL (a bookmarked link)", async () => {
  const fetchPage = vi.fn(async () => pageOf(ROWS, 2, 45));
  renderAt("/?page=2&sort_by=status&sort_order=desc&status=ACTIVE&q=al", table(fetchPage));
  await screen.findByRole("table");
  expect(fetchPage).toHaveBeenCalledWith({
    page: 2,
    page_size: 20,
    sort_by: "status",
    sort_order: "desc",
    status: "ACTIVE",
    q: "al",
  });
  expect((screen.getByLabelText("Status") as HTMLSelectElement).value).toBe("ACTIVE");
});

it("offers row actions in a keyboard-reachable menu", async () => {
  const onAction = vi.fn();
  const { user } = renderAt(
    "/",
    table(async () => pageOf(ROWS), { onAction }),
  );
  await screen.findByRole("table");
  const buttons = screen.getAllByRole("button", { name: "Row actions" });
  expect(buttons).toHaveLength(2);
  buttons[0]?.focus();
  await user.keyboard("{Enter}");
  const item = await screen.findByRole("menuitem", { name: "Suspend Alpha" });
  await user.click(item);
  expect(onAction).toHaveBeenCalledTimes(1);
});
