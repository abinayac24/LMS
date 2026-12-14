// Dataset Setup overview helpers (node --test). Synthetic values only.
import assert from "node:assert/strict";
import test from "node:test";
import { importProgress, overviewStats, relativeTime, sortEntries } from "./datasetStats.ts";

test("stats are counted from the real items and never invented", () => {
  const s = overviewStats({
    defaults: [{ key: "a" }, { key: "b" }],
    combined: [{ key: "c", importReady: true }, { key: "d", importReady: false }],
    items: [
      { status: "completed", updatedAt: "2026-01-01T10:00:00Z" },
      { status: "failed", updatedAt: "2026-01-03T10:00:00Z" },
      { status: "processing", updatedAt: "2026-01-02T10:00:00Z" },
      { status: "pending", updatedAt: "2026-01-02T11:00:00Z" },
    ],
  });
  assert.deepEqual({ ...s }, { available: 3, imported: 1, pending: 2, failed: 1, lastActivity: "2026-01-03T10:00:00Z" });
});

test("an empty institution has zeros and no last activity", () => {
  assert.deepEqual({ ...overviewStats({ defaults: [], items: [] }) }, { available: 0, imported: 0, pending: 0, failed: 0, lastActivity: null });
});

test("relative time wording", () => {
  const now = Date.parse("2026-06-01T12:00:00Z");
  assert.equal(relativeTime("2026-06-01T11:59:50Z", now), "just now");
  assert.equal(relativeTime("2026-06-01T11:30:00Z", now), "30 min ago");
  assert.equal(relativeTime("2026-06-01T07:00:00Z", now), "5 h ago");
  assert.match(relativeTime("2026-05-01T07:00:00Z", now), /^on /);
  assert.equal(relativeTime("garbage", now), "at an unknown time");
});

test("progress follows the stage the package reached", () => {
  assert.equal(importProgress("completed", "completed"), 100);
  assert.equal(importProgress("processing", "importing"), 80);
  assert.equal(importProgress("failed", "validating"), 35);
  assert.equal(importProgress("pending", null), 5);
});

test("sorting by status puts failures first, by level goes beginner to advanced", () => {
  const rows = [
    { title: "B", level: "Advanced", institution: { status: "imported" } },
    { title: "A", level: "Beginner", institution: { status: "failed" } },
    { title: "C", level: null, institution: null },
  ];
  assert.deepEqual(sortEntries(rows, "status").map((r) => r.title), ["A", "C", "B"]);
  assert.deepEqual(sortEntries(rows, "level").map((r) => r.title), ["A", "B", "C"]);
  assert.deepEqual(sortEntries(rows, "title").map((r) => r.title), ["A", "B", "C"]);
});
