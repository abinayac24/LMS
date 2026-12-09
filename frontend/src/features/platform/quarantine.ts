/**
 * Display model for the platform quarantine console. Pure functions only, so the wording and the input rules
 * can be checked without rendering. The backend decides everything: hiding or showing a button here is NOT a
 * control. Release is only ever the existing authorised API call; nothing here restores, publishes or deletes
 * a course.
 */

export type QuarantineState = "quarantined" | "released";
export type QuarantineAction = "quarantined" | "released";

export interface QuarantineEvent {
  action: QuarantineAction;
  reason: string;
  actor: string | null;
  at: string | null;
}

export interface QuarantineCopy {
  tenantId: string;
  institution: string;
  courseId: string;
  courseCode: string | null;
  courseTitle: string | null;
  courseStatus: string | null;
  datasetKey: string;
  packageSha256: string;
  state: QuarantineState;
  latest: QuarantineEvent;
  history: QuarantineEvent[];
}

export interface QuarantineList {
  copies: QuarantineCopy[];
  quarantined: number;
  released: number;
}

/** The server enforces the same bounds (5 to 1000 characters). */
export const REASON_MIN = 5;
export const REASON_MAX = 1000;

export const STATE_LABEL: Record<QuarantineState, string> = {
  quarantined: "Quarantined",
  released: "Released (still archived)",
};

export function stateBadge(state: QuarantineState): "danger" | "neutral" {
  return state === "quarantined" ? "danger" : "neutral";
}

/** A release needs a written reason; surrounding spaces do not count. */
export function reasonProblem(reason: string): string | null {
  const text = reason.trim();
  if (text.length < REASON_MIN) return `Write a reason of at least ${REASON_MIN} characters.`;
  if (text.length > REASON_MAX) return `The reason can be at most ${REASON_MAX} characters.`;
  return null;
}

export function canRelease(copy: Pick<QuarantineCopy, "state">): boolean {
  return copy.state === "quarantined";
}

/** What releasing does, and does not do. Shown in the confirmation dialog and tested. */
export function releaseConsequence(copy: Pick<QuarantineCopy, "institution" | "datasetKey">): string[] {
  return [
    `Lifts the platform quarantine on every quarantined copy of "${copy.datasetKey}" held by ${copy.institution}.`,
    "The course stays archived. Nothing is restored, published or deleted.",
    "The institution must restore the course itself; its own permissions and rules still apply.",
    "The release, your reason and your account are added to the permanent history and cannot be edited.",
  ];
}

export function courseLabel(copy: Pick<QuarantineCopy, "courseCode" | "courseTitle">): string {
  const parts = [copy.courseCode, copy.courseTitle].filter(Boolean);
  return parts.length ? parts.join(" · ") : "Course no longer available";
}

export function summary(list: Pick<QuarantineList, "quarantined" | "released">): string {
  const q = list.quarantined;
  const r = list.released;
  if (q === 0 && r === 0) return "No course copy has ever been quarantined.";
  const open = `${q} ${q === 1 ? "copy is" : "copies are"} quarantined`;
  return r > 0 ? `${open}; ${r} released earlier.` : `${open}.`;
}

export function shortSha(sha: string): string {
  return sha.length > 12 ? `${sha.slice(0, 12)}…` : sha;
}
