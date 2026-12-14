// Display model of Moodle backup submissions (node --test). Synthetic values only.
import assert from "node:assert/strict";
import test from "node:test";
import { checkFile, isRunning, pollInterval, submissionLabel, uploadState } from "./moodleUpload.ts";

const policy = (over = {}) => ({ mode: "disabled", accepting: false, code: "D6_POLICY_UNRESOLVED", message: "m", realBackupsAccepted: false, maxSizeMb: 200, ...over });

test("a closed policy disables upload and never claims it is operational", () => {
  const s = uploadState(policy());
  assert.equal(s.enabled, false);
  assert.match(s.heading, /not available/);
  assert.equal(uploadState(undefined).enabled, false);
});

test("synthetic mode is labelled as test only; real acceptance needs realBackupsAccepted", () => {
  const syn = uploadState(policy({ mode: "synthetic_test", accepting: true, code: null }));
  assert.equal(syn.enabled, true);
  assert.equal(syn.synthetic, true);
  assert.match(syn.heading, /synthetic/i);
  const real = uploadState(policy({ mode: "enabled", accepting: true, code: null, realBackupsAccepted: true }));
  assert.equal(real.synthetic, false);
});

test("file pre-check: only .mbz, non-empty, within the limit", () => {
  assert.equal(checkFile("a.mbz", 10, 1), null);
  assert.equal(checkFile("A.MBZ", 10, 1), null);
  assert.match(checkFile("a.zip", 10, 1), /\.mbz/);
  assert.match(checkFile("a.mbz", 0, 1), /empty/);
  assert.match(checkFile("a.mbz", 2 * 1024 * 1024, 1), /larger/);
});

test("statuses: waiting for platform review is a warning, never success; running states poll", () => {
  assert.equal(submissionLabel("awaiting_platform_review").variant, "warning");
  assert.equal(submissionLabel("scan_failed").variant, "danger");
  assert.equal(submissionLabel("something_new").label, "something_new");
  assert.equal(isRunning("scanning"), true);
  assert.equal(isRunning("awaiting_platform_review"), false);
  assert.equal(pollInterval([{ status: "converting" }]), 3000);
  assert.equal(pollInterval([{ status: "failed" }]), false);
  assert.equal(pollInterval([{ status: "awaiting_platform_review" }]), 5000);
  assert.equal(pollInterval(undefined), false);
});

test("the platform verdict is shown only while the submission has not been imported", async () => {
  const { platformVerdict, submissionLabel, isRunning } = await import("./moodleUpload.ts");
  assert.equal(platformVerdict({ status: "awaiting_platform_review", platformReview: { state: "approved", problems: [] } }).label, "Approved by the platform");
  assert.equal(platformVerdict({ status: "awaiting_platform_review", platformReview: { state: "pending", problems: [] } }), null);
  assert.equal(platformVerdict({ status: "imported", platformReview: { state: "approved", problems: [] } }), null);
  assert.equal(submissionLabel("imported").variant, "success");
  assert.equal(submissionLabel("import_failed").variant, "danger");
  assert.equal(isRunning("importing"), true);
});

import { NOT_ACTIVATED_MESSAGE, moodleAvailability, submissionProgress, submissionStages } from "./moodleUpload.ts";

test("availability: a missing migration is reported as not activated, never as open", () => {
  const a = moodleAvailability({ policy: policy(), listNotReady: true });
  assert.equal(a.kind, "not_activated");
  assert.equal(a.message, NOT_ACTIVATED_MESSAGE);
  assert.match(a.message, /migration 0024/);
  assert.equal(moodleAvailability({ policyFailed: true, policyErrorCode: "MOODLE_SUBMISSIONS_NOT_READY" }).kind, "not_activated");
});

test("availability: closed, test mode, open, no access, checking", () => {
  assert.equal(moodleAvailability({ policy: policy() }).kind, "closed");
  assert.equal(moodleAvailability({ policy: policy({ accepting: true, mode: "synthetic_test" }) }).kind, "test_mode");
  assert.equal(moodleAvailability({ policy: policy({ accepting: true, realBackupsAccepted: true }) }).kind, "open");
  assert.equal(moodleAvailability({ policyFailed: true, policyErrorCode: "FORBIDDEN" }).kind, "no_access");
  assert.equal(moodleAvailability({}).kind, "checking");
});

test("stages come only from the reported status", () => {
  const states = (status, review) => submissionStages({ status, platformReview: review ?? null }).map((s) => s.state);
  assert.deepEqual(states("scanning"), ["active", "waiting", "waiting", "waiting", "waiting"]);
  assert.deepEqual(states("conversion_failed"), ["done", "failed", "waiting", "waiting", "waiting"]);
  assert.deepEqual(states("awaiting_platform_review"), ["done", "done", "done", "active", "waiting"]);
  assert.deepEqual(states("awaiting_platform_review", { state: "approved", problems: [] }), ["done", "done", "done", "done", "waiting"]);
  assert.deepEqual(states("awaiting_platform_review", { state: "revoked", problems: [] }), ["done", "done", "done", "failed", "waiting"]);
  assert.deepEqual(states("import_failed", { state: "approved", problems: [] }), ["done", "done", "done", "done", "failed"]);
  assert.deepEqual(states("imported"), ["done", "done", "done", "done", "done"]);
  assert.equal(submissionProgress({ status: "imported" }), 100);
  assert.equal(submissionProgress({ status: "uploaded" }), 0);
});
