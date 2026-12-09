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
