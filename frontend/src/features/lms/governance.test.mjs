// Checks of the governance display model (no dependencies: Node's built-in test runner, run with
//   node --test frontend/src/features/lms/governance.test.mjs
// This covers the labels, states and blocked explanations the catalogue UI renders. It does NOT render React
// components (the project has no DOM test runner); the server-side gate is covered by the backend tests.
import assert from "node:assert/strict";
import test from "node:test";
import {
  GATES, GOVERNANCE_STATUS, NOT_REQUIRED, blockedExplanation, cardBadges, gateRows, governanceOf, isIncomplete, sourceLabel, retryOutlook,
} from "./governance.ts";

const external = (over = {}) => ({ required: true, status: "pending", approved: false, ...over });

test("a platform package shows no governance badges and is never described as blocked", () => {
  assert.deepEqual(cardBadges(NOT_REQUIRED), []);
  assert.equal(blockedExplanation(NOT_REQUIRED), null);
  assert.equal(governanceOf({}), NOT_REQUIRED);
  assert.equal(governanceOf({ governance: null }), NOT_REQUIRED);
  assert.equal(isIncomplete(NOT_REQUIRED), false);
});

test("every status has a label, a variant and an explanation; only approved is green", () => {
  for (const [status, s] of Object.entries(GOVERNANCE_STATUS)) {
    assert.ok(s.label && s.variant && s.explanation.length > 20, status);
  }
  assert.equal(GOVERNANCE_STATUS.approved.variant, "success");
  assert.equal(GOVERNANCE_STATUS.pending.variant, "warning");
  for (const bad of ["blocked", "stale", "invalid", "revoked"]) assert.equal(GOVERNANCE_STATUS[bad].variant, "danger", bad);
});

test("approved, pending, blocked, stale and invalid cards render the right badge", () => {
  assert.equal(cardBadges(external({ status: "approved", approved: true }))[0].label, "Review approved");
  assert.equal(cardBadges(external({ status: "pending" }))[0].label, "Review pending");
  assert.equal(cardBadges(external({ status: "blocked" }))[0].label, "Review blocked");
  assert.equal(cardBadges(external({ status: "stale" }))[0].label, "Review outdated");
  assert.equal(cardBadges(external({ status: "invalid" }))[0].label, "Review invalid");
});

test("an approved package is not described as blocked; every other external status is", () => {
  assert.equal(blockedExplanation(external({ status: "approved", approved: true })), null);
  for (const status of ["pending", "blocked", "stale", "invalid", "revoked"]) {
    assert.match(blockedExplanation(external({ status })), /\S/, status);
  }
  assert.match(blockedExplanation(external({ status: "stale" })), /changed after it was reviewed/);
});

test("an incomplete conversion is flagged even on an approved package", () => {
  const g = external({ status: "approved", approved: true, conversion: { complete: false, partial: 1, unsupported: 2 } });
  assert.equal(isIncomplete(g), true);
  assert.ok(cardBadges(g).some((b) => b.label === "Incomplete conversion"));
  assert.equal(isIncomplete(external({ conversion: { complete: true } })), false);
  assert.equal(isIncomplete(external({ conversion: null })), false); // unknown is not claimed to be complete or incomplete
});

test("unsupported items that still need a decision are counted, singular and plural", () => {
  assert.ok(cardBadges(external({ unsupported: { total: 1, accepted: 0, pending: 1, blocking: 0 } })).some((b) => b.label === "1 unsupported item to decide"));
  const two = cardBadges(external({ unsupported: { total: 2, accepted: 0, pending: 1, blocking: 1 } })).find((b) => b.label.includes("unsupported"));
  assert.equal(two.label, "2 unsupported items to decide");
  assert.equal(two.variant, "danger"); // a blocking item makes it red
  assert.ok(!cardBadges(external({ unsupported: { total: 3, accepted: 3, pending: 0, blocking: 0 } })).some((b) => b.label.includes("unsupported")));
});

test("gate rows keep a fixed order and list only the gates the server reported", () => {
  const rows = gateRows(external({ gates: { integrity: "approved", rights: "blocked", malware: "pending" } }));
  assert.deepEqual(rows.map((r) => r.gate), ["rights", "malware", "integrity"]);
  assert.deepEqual(rows.map((r) => r.state), ["blocked", "pending", "approved"]);
  assert.deepEqual(gateRows(external({})), []);
  assert.deepEqual(GATES, ["rights", "malware", "privacy", "unsupported", "completeness", "integrity", "scan", "approval"]);
});

test("a revoked approval is shown as revoked, with the quarantine note, and blocks", () => {
  const g = external({ status: "revoked", approved: false, revoked: true });
  assert.equal(cardBadges(g)[0].label, "Approval revoked");
  assert.match(blockedExplanation(g), /revoked/);
  assert.match(blockedExplanation(g), /quarantines/);
  const rows = gateRows(external({ gates: { approval: "blocked", scan: "approved" } }));
  assert.deepEqual(rows.map((r) => r.label), ["Server malware scan", "Authorised reviewer approval"]);
});

test("source type is shown in plain words; unknown types are shown as recorded", () => {
  assert.equal(sourceLabel("moodle_mbz"), "Moodle course backup (converted)");
  assert.equal(sourceLabel("moodle_backup"), "Moodle course backup (converted)");
  assert.equal(sourceLabel("vendor_x"), "vendor_x");
  assert.equal(sourceLabel(null), "Not recorded");
});

test("retry outlook: blocked failures are explained, not retryable; recovered ones are", () => {
  assert.deepEqual(retryOutlook([]), { retryable: 0, blocked: 0, notice: null });
  const revoked = { status: "failed", retryable: false, retryBlockedReason: "GOVERNANCE_REVOKED" };
  const one = retryOutlook([revoked]);
  assert.equal(one.retryable, 0);
  assert.equal(one.blocked, 1);
  assert.match(one.notice, /platform administrator/);
  assert.match(one.notice, /1 failed import cannot be retried/);
  const mixed = retryOutlook([revoked, { status: "failed", retryable: true }, { status: "completed" }]);
  assert.equal(mixed.retryable, 1);
  assert.equal(mixed.blocked, 1);
  // approval restored: the server now says retryable
  assert.deepEqual(retryOutlook([{ status: "failed", retryable: true }]), { retryable: 1, blocked: 0, notice: null });
  // an older server without the flag keeps the previous behaviour
  assert.equal(retryOutlook([{ status: "failed" }]).retryable, 1);
  assert.equal(retryOutlook([revoked, revoked]).notice.startsWith("2 failed imports cannot"), true);
});
