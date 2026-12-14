// Checks of the Moodle course-backup display model (Node's built-in test runner, no dependencies):
//   node --test frontend/src/features/lms/moodle.test.mjs
// Synthetic entries only; no real Moodle backup. This covers what the Moodle section SHOWS (stages, headline, counts)
// and the invariant that a stage is never "done" unless the server reported that check approved. It does not render
// React components (no DOM test runner); the server-side gates are covered by the backend integration tests.
import assert from "node:assert/strict";
import test from "node:test";
import { STAGE_STATE, isMoodlePackage, isMoodleSource, moodleHeadline, moodlePipeline, moodleSummary } from "./governance.ts";

const gates = (over = {}) => ({ rights: "approved", malware: "approved", privacy: "approved", unsupported: "approved", completeness: "approved", integrity: "approved", scan: "approved", approval: "approved", ...over });
const entry = (over = {}) => ({
  importReady: true,
  validation: { status: "valid" },
  source: { type: "moodle_mbz", reference: "synthetic-course" },
  institution: { status: "not_imported" },
  governance: {
    required: true, status: "approved", approved: true, gates: gates(),
    rights: { status: "approved", rightsHolder: "Synthetic Holder", licence: "CC-BY-4.0", grantReference: "SYN-1", grantScope: "all-institutions" },
    privacy: { status: "approved", findings: 3, unresolved: 0 },
    unsupported: { total: 16, accepted: 16, pending: 0, blocking: 0 },
    conversion: { complete: false, converted: 10, partial: 2, unsupported: 13 },
    serverScan: { status: "clean", scanner: "ClamAV", scannerVersion: "1.4.7", filesScanned: 88, scannedAt: "2026-12-10" },
    approval: { status: "approved", reviewer: "reviewer@example.invalid", decidedAt: "2026-12-10" },
  },
  ...over,
});
const stage = (e, id) => moodlePipeline(e).find((s) => s.id === id);

test("only a package whose recorded source is a converted Moodle backup is a Moodle package", () => {
  assert.equal(isMoodleSource("moodle_mbz"), true);
  assert.equal(isMoodleSource("moodle_backup"), true);
  assert.equal(isMoodleSource("exercism"), false);
  assert.equal(isMoodleSource(null), false);
  assert.equal(isMoodlePackage(entry()), true);
  assert.equal(isMoodlePackage({ governance: { required: false, status: "not_required", approved: true } }), false);
  assert.equal(isMoodlePackage({ source: null }), false);
});

test("an approved, importable package: platform steps done, import is the next step, publishing has not started", () => {
  const s = moodlePipeline(entry());
  assert.equal(s.length, 9);
  assert.deepEqual(s.slice(0, 7).map((x) => x.state), Array(7).fill("done"));
  assert.equal(stage(entry(), "import").state, "pending");
  assert.match(stage(entry(), "import").detail, /select it for import/i);
  assert.equal(stage(entry(), "publish").state, "waiting");
  assert.equal(moodleHeadline(entry()).label, "Ready to import");
});

test("an incomplete conversion is reported with its counts, never as complete", () => {
  assert.match(stage(entry(), "converted").detail, /Detected by conversion: 10 converted, 2 partly converted, 13 unsupported activities/);
  assert.match(stage(entry(), "converted").detail, /Nothing unsupported is shown to learners/);
});

test("pending review: the package waits for the platform and cannot be imported", () => {
  const e = entry({
    importReady: false,
    governance: { ...entry().governance, status: "pending", approved: false, gates: gates({ rights: "pending", approval: "pending", scan: "pending" }), serverScan: null, approval: null },
  });
  assert.equal(stage(e, "rights").state, "pending");
  assert.equal(stage(e, "scan").state, "pending");
  assert.match(stage(e, "scan").detail, /has not scanned/);
  assert.equal(stage(e, "approval").state, "pending");
  assert.equal(stage(e, "import").state, "waiting");
  assert.match(stage(e, "import").detail, /Waiting for the platform/);
  assert.equal(moodleHeadline(e).label, "Waiting for platform review");
  assert.equal(moodleHeadline(e).variant, "warning");
});

test("an infected or failed scan blocks the scan stage and the package", () => {
  for (const status of ["infected", "failed"]) {
    const e = entry({ importReady: false, governance: { ...entry().governance, status: "blocked", approved: false, gates: gates({ scan: "blocked", approval: "pending" }), serverScan: { status } } });
    assert.equal(stage(e, "scan").state, "blocked", status);
    assert.equal(moodleHeadline(e).label, "Review blocked", status);
    assert.equal(moodleHeadline(e).bucket, "blocked", status);
    assert.equal(moodleHeadline(e).variant, "danger", status);
  }
});

test("an unavailable or inconclusive scan is pending, never done", () => {
  for (const status of ["unavailable", "inconclusive", "missing"]) {
    const e = entry({ governance: { ...entry().governance, serverScan: { status } } });
    assert.equal(stage(e, "scan").state, "pending", status);
  }
});

test("a revoked approval blocks the approval stage and the package", () => {
  const e = entry({ importReady: false, governance: { ...entry().governance, status: "revoked", approved: false, revoked: true, gates: gates({ approval: "blocked" }) } });
  assert.equal(stage(e, "approval").state, "blocked");
  assert.match(stage(e, "approval").detail, /revoked/i);
  assert.equal(moodleHeadline(e).label, "Approval revoked");
  assert.equal(moodleHeadline(e).bucket, "blocked");
});

test("unsupported activities that still need a decision are pending and are counted", () => {
  const e = entry({ importReady: false, governance: { ...entry().governance, status: "pending", approved: false, gates: gates({ unsupported: "pending" }), unsupported: { total: 16, accepted: 10, pending: 6, blocking: 0 } } });
  assert.equal(stage(e, "unsupported").state, "pending");
  assert.match(stage(e, "unsupported").detail, /16 item\(s\): 10 accepted, 6 awaiting a decision/);
});

test("rights, privacy and unsupported stages are done only when the server reported the gate approved", () => {
  for (const gate of ["rights", "privacy", "unsupported", "approval"]) {
    const id = gate;
    for (const state of ["pending", "blocked", undefined]) {
      const g = { ...entry().governance, gates: gates({ [gate]: state }) };
      if (state === undefined) delete g.gates[gate];
      const s = stage(entry({ importReady: false, governance: g }), id);
      assert.notEqual(s.state, "done", `${gate}=${state}`);
    }
  }
});

test("an invalid package fails the validation stage", () => {
  const e = entry({ importReady: false, validation: { status: "invalid" } });
  assert.equal(stage(e, "validated").state, "blocked");
  assert.equal(moodleHeadline(e).label, "Package invalid");
  assert.equal(moodleHeadline(e).bucket, "blocked");
});

test("a running import is in progress; a failed import shows its message and is blocked", () => {
  for (const status of ["queued", "processing"]) {
    const e = entry({ institution: { status } });
    assert.equal(stage(e, "import").state, "active", status);
    assert.equal(moodleHeadline(e).label, "Importing");
  }
  const failed = entry({ institution: { status: "failed", errorMessage: "COURSE_CODE_EXISTS" } });
  assert.equal(stage(failed, "import").state, "blocked");
  assert.equal(stage(failed, "import").detail, "COURSE_CODE_EXISTS");
  assert.equal(moodleHeadline(failed).label, "Import failed");
});

test("after an import the course is a DRAFT: the import is done, publishing is still pending, nothing says published", () => {
  const e = entry({ institution: { status: "imported" } });
  assert.equal(stage(e, "import").state, "done");
  assert.match(stage(e, "import").detail, /not published/i);
  assert.equal(stage(e, "publish").state, "pending");
  assert.match(stage(e, "publish").detail, /Nothing is published automatically/);
  assert.equal(moodleHeadline(e).label, "Imported as draft");
  for (const s of moodlePipeline(e)) assert.doesNotMatch(s.detail + s.label, /\b(was|has been|is now|now) published\b|\bpublished (course|successfully)\b/i);
});

test("every stage has a label, an actor and a known state", () => {
  for (const s of moodlePipeline(entry())) {
    assert.ok(s.label && s.actor && s.detail, s.id);
    assert.ok(STAGE_STATE[s.state], s.id);
  }
});

test("the summary puts every package in exactly one bucket", () => {
  const rows = [
    entry(),
    entry({ institution: { status: "imported" } }),
    entry({ importReady: false, governance: { ...entry().governance, status: "pending", approved: false } }),
    entry({ importReady: false, governance: { ...entry().governance, status: "revoked", approved: false, revoked: true } }),
    entry({ institution: { status: "failed" } }),
  ];
  const s = moodleSummary(rows);
  assert.equal(s.total, 5);
  assert.equal(s.ready + s.waiting + s.blocked + s.imported, 5);
  assert.deepEqual({ ready: s.ready, waiting: s.waiting, blocked: s.blocked, imported: s.imported }, { ready: 1, waiting: 1, blocked: 2, imported: 1 });
  assert.deepEqual(moodleSummary([]), { total: 0, ready: 0, waiting: 0, blocked: 0, imported: 0 });
});

test("a tampered (invalid) or outdated review names its cause and is blocked", () => {
  for (const [status, label] of [["invalid", "Review invalid"], ["stale", "Review outdated"], ["blocked", "Review blocked"]]) {
    const e = entry({ importReady: false, governance: { ...entry().governance, status, approved: false } });
    assert.equal(moodleHeadline(e).label, label, status);
    assert.equal(moodleHeadline(e).bucket, "blocked", status);
  }
});

test("nothing blocked or waiting is ever bucketed as ready", () => {
  for (const status of ["pending", "blocked", "stale", "invalid", "revoked"]) {
    const e = entry({ importReady: false, governance: { ...entry().governance, status, approved: false } });
    assert.notEqual(moodleHeadline(e).bucket, "ready", status);
    assert.notEqual(moodleHeadline(e).label, "Ready to import", status);
  }
});

test("the two unsupported counts are shown separately, unchanged and never merged", () => {
  // the fixture reproduces the real shape: 13 activities unsupported by conversion, 16 items needing a reviewer decision
  const conv = stage(entry(), "converted").detail;
  const rev = stage(entry(), "unsupported").detail;
  assert.match(conv, /13 unsupported activities/);
  assert.doesNotMatch(conv, /\b16\b/);
  assert.match(rev, /Reviewer decisions: 16 item\(s\): 16 accepted, 0 awaiting a decision, 0 blocking/);
  assert.doesNotMatch(rev, /\b13\b/);
  assert.match(rev, /Counted separately from the activities detected by conversion/);
});

test("no blocked, revoked, invalid or infected state is described with temporary wording", () => {
  const states = [
    entry({ importReady: false, governance: { ...entry().governance, status: "revoked", approved: false, revoked: true } }),
    entry({ importReady: false, governance: { ...entry().governance, status: "invalid", approved: false } }),
    entry({ importReady: false, governance: { ...entry().governance, status: "blocked", approved: false, gates: gates({ scan: "blocked" }), serverScan: { status: "infected" } } }),
  ];
  for (const e of states) {
    const h = moodleHeadline(e);
    assert.doesNotMatch(h.label + " " + h.explanation, /\byet\b|until then|for now/i);
  }
});
