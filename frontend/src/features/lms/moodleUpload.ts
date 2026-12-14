// Display model for Moodle backup submissions (uploaded .mbz files). Pure functions, no React, so Node's test runner
// can check them. The SERVER decides everything (policy gate, scan, conversion, validation); this file only turns the
// status the server reported into words. It never marks a step done on its own.

export interface SubmissionView {
  id: string;
  status: string;
  filename: string;
  sizeBytes: number | null;
  datasetKey: string | null;
  errorCode: string | null;
  errorMessage: string | null;
  attempt: number;
  canRetry: boolean;
  nextStep: string;
  createdAt: string;
  platformReview?: { state: string; reason?: string | null; problems: string[] } | null;
  canImport?: boolean;
  courseId?: string | null;
  importErrorCode?: string | null;
  importErrorMessage?: string | null;
  scan?: { status?: string } | null;
  conversion?: Record<string, unknown> | null;
  validation?: Record<string, unknown> | null;
}

export interface UploadPolicyView {
  mode: string;
  accepting: boolean;
  code: string | null;
  message: string;
  realBackupsAccepted: boolean;
  maxSizeMb: number;
}

export type SubmissionVariant = "success" | "warning" | "danger" | "info" | "neutral";

const RUNNING = ["uploading", "uploaded", "scanning", "converting", "validating", "importing"];
const LABELS: Record<string, [string, SubmissionVariant]> = {
  uploading: ["Uploading", "info"],
  uploaded: ["Queued", "info"],
  scanning: ["Scanning for malware", "info"],
  scan_failed: ["Scan did not pass", "danger"],
  converting: ["Converting", "info"],
  conversion_failed: ["Conversion failed", "danger"],
  validating: ["Validating package", "info"],
  validation_failed: ["Validation failed", "danger"],
  awaiting_platform_review: ["Waiting for platform review", "warning"],
  importing: ["Importing as draft", "info"],
  imported: ["Imported as draft course", "success"],
  import_failed: ["Import failed", "danger"],
  failed: ["Failed", "danger"],
};

const PLATFORM: Record<string, [string, SubmissionVariant]> = {
  approved: ["Approved by the platform", "success"],
  rejected: ["Rejected by the platform", "danger"],
  revoked: ["Approval revoked", "danger"],
  stale: ["Approval no longer matches", "danger"],
};

/** The platform reviewer's verdict as reported by the server; null while the review is still pending. */
export function platformVerdict(row: Pick<SubmissionView, "platformReview" | "status">): { label: string; variant: SubmissionVariant } | null {
  if (row.status !== "awaiting_platform_review" && row.status !== "import_failed") return null;
  const hit = row.platformReview ? PLATFORM[row.platformReview.state] : undefined;
  return hit ? { label: hit[0], variant: hit[1] } : null;
}

export function isRunning(status: string): boolean {
  return RUNNING.includes(status);
}

export function submissionLabel(status: string): { label: string; variant: SubmissionVariant } {
  const [label, variant] = LABELS[status] ?? [status, "neutral"];
  return { label, variant };
}

/** Poll while anything is being processed (fast) or waits for the platform review (slow); stop otherwise. */
export function pollInterval(rows: SubmissionView[] | undefined): number | false {
  if (rows?.some((r) => isRunning(r.status))) return 3000;
  // a submission waiting for the platform reviewer changes without any action here: look again every few seconds
  return rows?.some((r) => r.status === "awaiting_platform_review") ? 5000 : false;
}

/** Client-side pre-check (the server repeats every check). Returns a message, or null when the file may be sent. */
export function checkFile(name: string, size: number, maxMb: number): string | null {
  if (!name.toLowerCase().endsWith(".mbz")) return "Choose a Moodle backup file ending in .mbz.";
  if (size <= 0) return "The file is empty.";
  if (size > maxMb * 1024 * 1024) return `The file is larger than the ${maxMb} MB limit.`;
  return null;
}

/** What the admin may do with the file selector. Closed policy = disabled, with the server's own explanation. */
export function uploadState(policy: UploadPolicyView | undefined): { enabled: boolean; heading: string; synthetic: boolean } {
  if (!policy) return { enabled: false, heading: "Checking whether Moodle backup upload is available…", synthetic: false };
  if (!policy.accepting) return { enabled: false, heading: "Moodle backup upload is not available", synthetic: false };
  if (!policy.realBackupsAccepted) {
    return { enabled: true, heading: "Test mode: synthetic test backups only. Real Moodle backups are not accepted.", synthetic: true };
  }
  return { enabled: true, heading: "Upload a Moodle backup (.mbz)", synthetic: false };
}

// ---- availability of the Moodle feature in THIS environment (separate from whether the screen exists) ----

export const NOT_ACTIVATED_MESSAGE =
  "Moodle integration is configured but not activated for this environment. Database migration 0024 and owner authorization are required.";

export type Availability =
  | { kind: "checking" | "not_activated" | "no_access" | "error" | "closed" | "test_mode" | "open"; label: string; variant: SubmissionVariant; message: string };

/** Turns what the API reported into one honest status line. Never reports "open" unless the server's policy says so. */
export function moodleAvailability(input: {
  policy?: UploadPolicyView; policyErrorCode?: string | null; policyFailed?: boolean; listNotReady?: boolean;
}): Availability {
  if (input.listNotReady || input.policyErrorCode === "MOODLE_SUBMISSIONS_NOT_READY") {
    return { kind: "not_activated", label: "Not activated for this environment", variant: "warning", message: NOT_ACTIVATED_MESSAGE };
  }
  if (input.policyFailed) {
    if (input.policyErrorCode === "FORBIDDEN" || input.policyErrorCode === "PERMISSION_DENIED") {
      return { kind: "no_access", label: "Not available to your role", variant: "neutral", message: "You need course management access to upload Moodle backups." };
    }
    return { kind: "error", label: "Status unavailable", variant: "danger", message: "The Moodle upload status could not be read. Try again." };
  }
  const p = input.policy;
  if (!p) return { kind: "checking", label: "Checking…", variant: "neutral", message: "Checking whether Moodle backup upload is available…" };
  if (!p.accepting) return { kind: "closed", label: "Uploads closed", variant: "warning", message: p.message };
  if (!p.realBackupsAccepted) return { kind: "test_mode", label: "Test mode (synthetic backups only)", variant: "info", message: p.message };
  return { kind: "open", label: "Uploads open", variant: "success", message: p.message };
}

export const WORKFLOW: { id: string; title: string; text: string }[] = [
  { id: "upload", title: "Upload", text: "Your institution sends a .mbz backup." },
  { id: "checks", title: "Server checks", text: "Malware scan, conversion and package validation." },
  { id: "review", title: "Platform review", text: "A platform reviewer checks rights, privacy and unsupported activities." },
  { id: "import", title: "Import as draft", text: "After approval your institution creates a draft course." },
  { id: "publish", title: "Review and publish", text: "Staff review the draft; publishing is a separate permission." },
];

export type StageState = "done" | "active" | "waiting" | "failed";
export interface StageView { id: string; label: string; state: StageState; text: string }

const STAGE_LABEL: Record<StageState, string> = { done: "Passed", active: "In progress", waiting: "Not started", failed: "Failed" };

/** Per-step view derived ONLY from the status the server reported (nothing is marked passed on its own). */
export function submissionStages(s: Pick<SubmissionView, "status" | "platformReview">): StageView[] {
  const st = s.status;
  const verdict = s.platformReview?.state;
  const at = (id: string): StageState => {
    const reached = (list: string[]) => list.includes(st);
    if (id === "scan") {
      if (st === "scan_failed") return "failed";
      if (st === "scanning") return "active";
      return reached(["converting", "conversion_failed", "validating", "validation_failed", "awaiting_platform_review", "importing", "imported", "import_failed"]) ? "done" : "waiting";
    }
    if (id === "conversion") {
      if (st === "conversion_failed") return "failed";
      if (st === "converting") return "active";
      return reached(["validating", "validation_failed", "awaiting_platform_review", "importing", "imported", "import_failed"]) ? "done" : "waiting";
    }
    if (id === "validation") {
      if (st === "validation_failed") return "failed";
      if (st === "validating") return "active";
      return reached(["awaiting_platform_review", "importing", "imported", "import_failed"]) ? "done" : "waiting";
    }
    if (id === "review") {
      if (st === "awaiting_platform_review" || st === "import_failed") {
        if (verdict === "approved") return "done";
        if (verdict === "rejected" || verdict === "revoked" || verdict === "stale") return "failed";
        return st === "awaiting_platform_review" ? "active" : "waiting";
      }
      return reached(["importing", "imported"]) ? "done" : "waiting";
    }
    if (st === "importing") return "active";
    if (st === "imported") return "done";
    return st === "import_failed" ? "failed" : "waiting";
  };
  const defs: [string, string][] = [["scan", "Malware scan"], ["conversion", "Conversion"], ["validation", "Validation"], ["review", "Platform review"], ["import", "Draft import"]];
  return defs.map(([id, label]) => {
    const state = at(id);
    let text = STAGE_LABEL[state];
    if (id === "review") text = state === "done" ? "Approved" : state === "active" ? "Waiting for reviewer" : state === "failed" ? (verdict === "revoked" ? "Revoked" : verdict === "stale" ? "No longer matches" : "Rejected") : "Not started";
    return { id, label, state, text };
  });
}

/** Share of the five steps passed, for the progress bar. */
export function submissionProgress(s: Pick<SubmissionView, "status" | "platformReview">): number {
  const stages = submissionStages(s);
  return Math.round((stages.filter((x) => x.state === "done").length / stages.length) * 100);
}
