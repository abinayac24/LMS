// Display-model checks for the platform quarantine console (Node's built-in runner, no dependencies):
//   node --test frontend/src/features/platform/quarantine.test.mjs
// Covers wording, the release-reason rule and which copies can be released. It does NOT render React (the project
// has no DOM test runner); authorisation, the database lock and the audit trail are covered by the backend tests.
import assert from "node:assert/strict";
import test from "node:test";
import {
  REASON_MAX, canRelease, courseLabel, reasonProblem, releaseConsequence, shortSha, stateBadge, summary,
} from "./quarantine.ts";

const copy = (over = {}) => ({
  tenantId: "t", institution: "College A", courseId: "c", courseCode: "EXT101", courseTitle: "Converted Course",
  courseStatus: "archived", datasetKey: "moodle-x", packageSha256: "a".repeat(64), state: "quarantined",
  latest: { action: "quarantined", reason: "licence withdrawn", actor: "r@platform.test", at: "2026-12-08T10:00:00Z" },
  history: [], ...over,
});

test("a release needs a written reason of 5 to 1000 characters after trimming", () => {
  assert.match(reasonProblem(""), /at least 5/);
  assert.match(reasonProblem("   ab   "), /at least 5/);
  assert.equal(reasonProblem("  rights restored  "), null);
  assert.match(reasonProblem("x".repeat(REASON_MAX + 1)), /at most 1000/);
  assert.equal(reasonProblem("x".repeat(REASON_MAX)), null);
});

test("only a quarantined copy can be released; a released one offers no action", () => {
  assert.equal(canRelease(copy()), true);
  assert.equal(canRelease(copy({ state: "released" })), false);
});

test("the release dialog says the course stays archived and nothing is restored, published or deleted", () => {
  const text = releaseConsequence(copy()).join(" ");
  assert.match(text, /College A/);
  assert.match(text, /moodle-x/);
  assert.match(text, /stays archived/);
  assert.match(text, /Nothing is restored, published or deleted/);
  assert.match(text, /institution must restore the course itself/);
  assert.match(text, /cannot be edited/);
});

test("states, labels and summaries", () => {
  assert.equal(stateBadge("quarantined"), "danger");
  assert.equal(stateBadge("released"), "neutral");
  assert.equal(courseLabel(copy()), "EXT101 · Converted Course");
  assert.equal(courseLabel(copy({ courseCode: null, courseTitle: null })), "Course no longer available");
  assert.equal(summary({ quarantined: 0, released: 0 }), "No course copy has ever been quarantined.");
  assert.equal(summary({ quarantined: 1, released: 0 }), "1 copy is quarantined.");
  assert.equal(summary({ quarantined: 2, released: 3 }), "2 copies are quarantined; 3 released earlier.");
  assert.equal(shortSha("a".repeat(64)), `${"a".repeat(12)}…`);
});
