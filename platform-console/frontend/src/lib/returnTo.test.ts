import { expect, it } from "vitest";

import { DEFAULT_LANDING, safeReturnTo } from "@/lib/returnTo";

it("accepts a same-origin path, with its query", () => {
  expect(safeReturnTo("/platform-users")).toBe("/platform-users");
  expect(safeReturnTo("/platform-users?status=ACTIVE&page=2")).toBe(
    "/platform-users?status=ACTIVE&page=2",
  );
});

it.each([
  null,
  undefined,
  "",
  "dashboard",
  "https://evil.example",
  "http://evil.example/x",
  "//evil.example",
  "/\\evil.example",
  "/%0d%0a" + "\n",
  "/a\tb",
  "javascript:alert(1)",
  "/login",
  "/login?next=/x",
  "/accept-invitation#token=abc",
])("falls back to the dashboard for %j", (value) => {
  expect(safeReturnTo(value)).toBe(DEFAULT_LANDING);
});
