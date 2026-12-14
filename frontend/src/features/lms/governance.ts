/**
 * Display model for the governance of externally sourced dataset packages (rights, malware scan, privacy review,
 * unsupported content, integrity). Pure functions only, so the labels and states can be checked without rendering.
 * The backend decides; this file only explains. Hiding or showing anything here is NOT a control: the catalogue
 * refuses to import a blocked package no matter what the screen does.
 */

export type BadgeVariant = "neutral" | "info" | "success" | "danger" | "warning" | "primary" | "outline";
export type GovernanceStatus = "not_required" | "approved" | "pending" | "blocked" | "stale" | "invalid" | "revoked";
export type GateState = "approved" | "pending" | "blocked";
export const GATES = ["rights", "malware", "privacy", "unsupported", "completeness", "integrity", "scan", "approval"] as const;
export type GateName = (typeof GATES)[number];

export interface Governance {
  required: boolean;
  status: GovernanceStatus;
  approved: boolean;
  version?: string;
  gates?: Partial<Record<GateName, GateState>>;
  errors?: { code: string; gate: string; message: string }[];
  source?: { type: string; reference: string } | null;
  rights?: { status: string; rightsHolder: string | null; licence: string | null; licenceUrl?: string | null; grantReference: string | null; grantScope: string | null } | null;
  malware?: { status: string; scanner?: string | null; scannerVersion?: string | null; scannedAt?: string | null } | null;
  privacy?: { status: string; policyVersion?: string | null; emailPolicy?: string | null; emailOptOut?: boolean | null; findings?: number; unresolved?: number } | null;
  unsupported?: { total: number; accepted: number; pending: number; blocking: number } | null;
  conversion?: { complete: boolean | null; converted?: number | null; partial?: number | null; unsupported?: number | null } | null;
  review?: { status: string; reviewer: string | null; reviewedAt: string | null } | null;
  /** the malware scan the SERVER ran on the package contents (evidence is recorded server-side) */
  serverScan?: { status: string; scanner?: string | null; scannerVersion?: string | null; scannedAt?: string | null; filesScanned?: number | null; infectedCount?: number | null } | null;
  /** the authenticated platform reviewer's decision (approved / rejected / revoked); not free text */
  approval?: { status: string; reviewer?: string | null; reviewerId?: string | null; decidedAt?: string | null; reason?: string | null; authenticated?: boolean } | null;
  revoked?: boolean;
  registeredExternal?: boolean;
}

export const NOT_REQUIRED: Governance = { required: false, status: "not_required", approved: true };

export const GOVERNANCE_STATUS: Record<GovernanceStatus, { label: string; variant: BadgeVariant; explanation: string }> = {
  not_required: { label: "Platform package", variant: "neutral", explanation: "Written by the platform's own authors; no external review is needed." },
  approved: { label: "Review approved", variant: "success", explanation: "Rights, malware scan, privacy and unsupported content were reviewed and approved for this exact package." },
  pending: { label: "Review pending", variant: "warning", explanation: "A reviewer still has to complete one or more checks. The package cannot be imported yet." },
  blocked: { label: "Review blocked", variant: "danger", explanation: "A check failed or was rejected. The package cannot be imported." },
  stale: { label: "Review outdated", variant: "danger", explanation: "The package changed after it was reviewed, so the earlier approval no longer applies and must be repeated." },
  revoked: { label: "Approval revoked", variant: "danger", explanation: "An authorised reviewer revoked the approval of this package. It cannot be imported until it is reviewed and approved again. Institutions that already imported it keep their copy until the platform administrator quarantines it." },
  invalid: { label: "Review invalid", variant: "danger", explanation: "The review record is malformed, inconsistent or was changed after it was sealed. It is not trusted." },
};

export const GATE_LABEL: Record<GateName, string> = {
  rights: "Source and rights",
  malware: "Malware scan",
  privacy: "Privacy review",
  unsupported: "Unsupported content",
  completeness: "Incomplete conversion",
  integrity: "Package binding and seal",
  scan: "Server malware scan",
  approval: "Authorised reviewer approval",
};

export const GATE_STATE: Record<GateState, { label: string; variant: BadgeVariant }> = {
  approved: { label: "Approved", variant: "success" },
  pending: { label: "Pending", variant: "warning" },
  blocked: { label: "Blocked", variant: "danger" },
};

/** The governance block of an entry; an absent block means a platform package. */
export function governanceOf(entry: { governance?: Governance | null }): Governance {
  return entry.governance ?? NOT_REQUIRED;
}

/** One line per gate, in a fixed order, for the details panel. */
export function gateRows(g: Governance): { gate: GateName; label: string; state: GateState }[] {
  return GATES.filter((name) => g.gates?.[name] !== undefined).map((name) => ({
    gate: name,
    label: GATE_LABEL[name],
    state: g.gates?.[name] as GateState,
  }));
}

/** True when the conversion that produced the package left content out (the INCOMPLETE warning). */
export function isIncomplete(g: Governance): boolean {
  return g.required && g.conversion?.complete === false;
}

/** Short badges for a catalogue card: [] for a platform package. */
export function cardBadges(g: Governance): { label: string; variant: BadgeVariant; title: string }[] {
  if (!g.required) return [];
  const s = GOVERNANCE_STATUS[g.status];
  const out = [{ label: s.label, variant: s.variant, title: s.explanation }];
  if (isIncomplete(g)) {
    out.push({ label: "Incomplete conversion", variant: "warning", title: "Some source content was not converted (partial or unsupported)." });
  }
  const pending = g.unsupported?.pending ?? 0;
  const blocking = g.unsupported?.blocking ?? 0;
  if (pending + blocking > 0) {
    out.push({ label: `${pending + blocking} unsupported item${pending + blocking === 1 ? "" : "s"} to decide`, variant: blocking > 0 ? "danger" : "warning", title: "Unsupported content needs a reviewer decision." });
  }
  return out;
}

/** Why an unavailable package is blocked, in plain words (the API's problem messages are shown as well). */
export function blockedExplanation(g: Governance): string | null {
  if (!g.required || g.approved) return null;
  return GOVERNANCE_STATUS[g.status].explanation;
}

/** Reader-friendly name of a package's recorded source type. Unknown types are shown as recorded. */
export function sourceLabel(type: string | null | undefined): string {
  if (!type) return "Not recorded";
  if (type === "moodle_mbz" || type === "moodle_backup") return "Moodle course backup (converted)";
  return type;
}

export interface RetryItem { status: string; retryable?: boolean; retryBlockedReason?: string | null }

/**
 * What the Retry control should do for a set of dataset items. Retry is actionable only for failed items the server
 * says are retryable (the package is import-ready now). Failed items whose package is no longer approved are counted
 * as blocked and explained instead. Display only: the server refuses a blocked retry and the worker re-checks.
 */
export function retryOutlook(items: readonly RetryItem[]): { retryable: number; blocked: number; notice: string | null } {
  const failed = items.filter((i) => i.status === "failed");
  const retryable = failed.filter((i) => i.retryable === true).length;
  // an older server that does not send the flag keeps the previous behaviour (retry offered)
  const unknown = failed.filter((i) => i.retryable === undefined).length;
  const blocked = failed.length - retryable - unknown;
  const notice = blocked > 0
    ? `${blocked === 1 ? "1 failed import cannot" : `${blocked} failed imports cannot`} be retried: the platform does not currently approve ${blocked === 1 ? "its package" : "their packages"}. Ask your platform administrator to review ${blocked === 1 ? "it" : "them"}; Retry appears here again once approval is restored.`
    : null;
  return { retryable: retryable + unknown, blocked, notice };
}

/* ------------------------------------------------------------------------------------------------------------
 * Moodle course backups: where each package stands on its way to a draft course.
 *
 * Pure display logic over what the catalogue API already returns (governance gates, validation, this
 * institution's import state). Nothing here decides or approves anything: the server refuses a blocked package
 * whatever the screen shows, and a stage is "done" only when the server reported that gate approved.
 * ------------------------------------------------------------------------------------------------------------ */

export function isMoodleSource(type: string | null | undefined): boolean {
  return type === "moodle_mbz" || type === "moodle_backup";
}

/** True for a package whose recorded source is a converted Moodle backup. */
export function isMoodlePackage(entry: { source?: { type: string } | null; governance?: Governance | null }): boolean {
  return isMoodleSource(entry.source?.type ?? entry.governance?.source?.type);
}

export type StageState = "done" | "pending" | "blocked" | "active" | "waiting";
export type StageActor = "Platform operator" | "System" | "Platform reviewer" | "Your institution admin" | "Your staff";

export interface PipelineStage { id: string; label: string; actor: StageActor; state: StageState; detail: string }

export const STAGE_STATE: Record<StageState, { label: string; variant: BadgeVariant }> = {
  done: { label: "Done", variant: "success" },
  pending: { label: "Pending", variant: "warning" },
  blocked: { label: "Blocked", variant: "danger" },
  active: { label: "In progress", variant: "info" },
  waiting: { label: "Not started", variant: "neutral" },
};

export interface PipelineEntry {
  importReady?: boolean;
  validation?: { status: string };
  governance?: Governance | null;
  institution?: { status: string; errorMessage?: string | null } | null;
}

const gateState = (g: Governance, name: GateName): StageState => {
  const s = g.gates?.[name];
  return s === "approved" ? "done" : s === "blocked" ? "blocked" : "pending";
};

/**
 * The stages of the Moodle journey in order, each with its real state. Stages 1 to 7 come from the shared
 * catalogue's governance record (platform side); 8 is this institution's own import; 9 is the staff review that
 * always follows an import (imports are drafts and are never published automatically).
 */
export function moodlePipeline(entry: PipelineEntry): PipelineStage[] {
  const g = governanceOf(entry);
  const inst = entry.institution?.status ?? "not_imported";
  const platformReady = !!entry.importReady;
  const un = g.unsupported;
  const conv = g.conversion;
  const scan = g.serverScan;
  const revoked = g.status === "revoked" || g.revoked === true;

  const stages: PipelineStage[] = [
    {
      id: "converted", label: "Moodle backup converted to a course package", actor: "Platform operator", state: "done",
      detail: conv
        ? conv.complete === false
          ? `Detected by conversion: ${conv.converted ?? 0} converted, ${conv.partial ?? 0} partly converted, ${conv.unsupported ?? 0} unsupported activities. Nothing unsupported is shown to learners.`
          : "Converted completely."
        : "Converted offline by the platform; the conversion report is part of the review record.",
    },
    {
      id: "validated", label: "Package structure validated", actor: "System",
      state: entry.validation?.status === "valid" ? "done" : entry.validation?.status === "invalid" ? "blocked" : "pending",
      detail: entry.validation?.status === "valid" ? "The package passed the importer's own checks." : entry.validation?.status === "invalid" ? "The package failed validation and cannot be imported." : "Not validated yet.",
    },
    {
      id: "rights", label: "Source, copyright and licence", actor: "Platform reviewer", state: gateState(g, "rights"),
      detail: g.rights?.rightsHolder
        ? `Rights holder: ${g.rights.rightsHolder}${g.rights.licence ? ` · Licence: ${g.rights.licence}` : ""}${g.rights.grantReference ? ` · Permission: ${g.rights.grantReference}` : ""}`
        : "Rights holder, licence and written permission are not recorded.",
    },
    {
      id: "privacy", label: "Privacy review", actor: "Platform reviewer", state: gateState(g, "privacy"),
      detail: g.privacy ? `${g.privacy.unresolved ?? 0} of ${g.privacy.findings ?? 0} flagged item(s) unresolved.` : "No privacy review recorded.",
    },
    {
      id: "unsupported", label: "Unsupported Moodle activities reviewed", actor: "Platform reviewer", state: gateState(g, "unsupported"),
      detail: un ? `Reviewer decisions: ${un.total} item(s): ${un.accepted} accepted, ${un.pending} awaiting a decision, ${un.blocking} blocking. Counted separately from the activities detected by conversion (step 1), so the numbers can differ. None appears to learners.` : "No unsupported-content record.",
    },
    {
      id: "scan", label: "Malware scan by the server", actor: "System", state: scan?.status === "clean" ? "done" : scan && ["infected", "failed"].includes(scan.status) ? "blocked" : "pending",
      detail: scan && scan.status !== "missing"
        ? `${scan.status}${scan.scanner ? ` · ${scan.scanner}${scan.scannerVersion ? ` ${scan.scannerVersion}` : ""}` : ""}${scan.filesScanned != null ? ` · ${scan.filesScanned} file(s)` : ""}${scan.scannedAt ? ` · ${scan.scannedAt}` : ""}`
        : "The server has not scanned this package.",
    },
    {
      id: "approval", label: "Approval by an authorised platform reviewer", actor: "Platform reviewer",
      state: revoked ? "blocked" : gateState(g, "approval"),
      detail: revoked ? "The approval was revoked. The package cannot be imported until it is approved again." : g.approval && g.approval.status !== "none" ? `${g.approval.status}${g.approval.reviewer ? ` · ${g.approval.reviewer}` : ""}${g.approval.decidedAt ? ` · ${g.approval.decidedAt}` : ""}` : "No authorised reviewer has approved this package.",
    },
  ];

  const importState: StageState =
    inst === "imported" ? "done" : inst === "failed" ? "blocked" : inst === "queued" || inst === "processing" ? "active" : platformReady ? "pending" : "waiting";
  stages.push({
    id: "import", label: "Imported into your institution as a draft course", actor: "Your institution admin", state: importState,
    detail:
      inst === "imported" ? "A draft course exists in your institution. It is not published."
      : inst === "failed" ? (entry.institution?.errorMessage ?? "The import failed.")
      : inst === "queued" || inst === "processing" ? "The import is running."
      : platformReady ? "Ready: select it for import below." : "Waiting for the platform steps above.",
  });
  stages.push({
    id: "publish", label: "Review the draft, then publish and assign it", actor: "Your staff", state: inst === "imported" ? "pending" : "waiting",
    detail: inst === "imported" ? "Staff review every lesson, then publish and assign it. Nothing is published automatically." : "Starts after the import.",
  });
  return stages;
}

export type MoodleBucket = "ready" | "waiting" | "blocked" | "imported";
export type MoodleHeadline = { label: string; variant: BadgeVariant; explanation: string; bucket: MoodleBucket };

/** One-line status of a Moodle package for the list. Names the cause of a block; errs on the side of "not importable". */
export function moodleHeadline(entry: PipelineEntry): MoodleHeadline {
  const g = governanceOf(entry);
  const inst = entry.institution?.status;
  if (inst === "imported") return { label: "Imported as draft", variant: "success", explanation: "A draft course exists in your institution.", bucket: "imported" };
  if (inst === "queued" || inst === "processing") return { label: "Importing", variant: "info", explanation: "The import is running.", bucket: "ready" };
  if (inst === "failed") return { label: "Import failed", variant: "danger", explanation: "The import failed; see the details.", bucket: "blocked" };
  if (entry.importReady) return { label: "Ready to import", variant: "success", explanation: "Every platform check is approved for this exact package.", bucket: "ready" };
  if (g.status === "revoked" || g.revoked === true) return { label: "Approval revoked", variant: "danger", explanation: GOVERNANCE_STATUS.revoked.explanation, bucket: "blocked" };
  if (g.status === "blocked" || g.status === "stale" || g.status === "invalid") {
    return { label: GOVERNANCE_STATUS[g.status].label, variant: "danger", explanation: GOVERNANCE_STATUS[g.status].explanation, bucket: "blocked" };
  }
  if (entry.validation?.status === "invalid") return { label: "Package invalid", variant: "danger", explanation: "The package failed validation and cannot be imported.", bucket: "blocked" };
  return { label: "Waiting for platform review", variant: "warning", explanation: "A platform reviewer still has to finish one or more checks. It cannot be imported yet.", bucket: "waiting" };
}

export interface MoodleSummary { total: number; ready: number; waiting: number; blocked: number; imported: number }

/** Counts for the section header. Every package falls in exactly one of ready / waiting / blocked / imported. */
export function moodleSummary(entries: PipelineEntry[]): MoodleSummary {
  const out: MoodleSummary = { total: entries.length, ready: 0, waiting: 0, blocked: 0, imported: 0 };
  for (const e of entries) out[moodleHeadline(e).bucket]++;
  return out;
}
