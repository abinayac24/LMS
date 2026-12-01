import { Badge } from "@/components/ui/badge";
import { api } from "@/lib/api";

/** Shapes returned by the assignments API (`/courses/{id}/coursework`, `/coursework/...`, `/learn/coursework`). */
export interface FileRef {
  id: string;
  filename: string;
  extension: string;
  contentType: string;
  sizeBytes?: number | null;
  inline: boolean;
}

export interface Criterion {
  id?: string;
  title: string;
  description?: string | null;
  maxMarks: number;
  position?: number;
}

export type Lifecycle = "draft" | "scheduled" | "published" | "closed" | "archived";

export interface Assignment {
  id: string;
  courseId: string;
  title: string;
  instructions: string;
  maxMarks: number;
  dueAt?: string | null;
  publishAt?: string | null;
  publishedAt?: string | null;
  closedAt?: string | null;
  archivedAt?: string | null;
  allowText: boolean;
  allowFile: boolean;
  allowLate: boolean;
  allowResubmission: boolean;
  maxFiles: number;
  maxFileMb: number;
  allowedExtensions?: string[] | null;
  status: Lifecycle;
  version: number;
  createdAt: string;
  updatedAt: string;
  resources: FileRef[];
  rubric: Criterion[];
  enrolled?: number | null;
  submitted?: number | null;
  evaluated?: number | null;
  late?: number | null;
  pendingEvaluation?: number | null;
  averageMarks?: number | null;
}

export interface Score {
  criterionId: string;
  title: string;
  maxMarks: number;
  marks: number;
  comment?: string | null;
}

export interface Attempt {
  id: string;
  attemptNo: number;
  textResponse?: string | null;
  isLate: boolean;
  status: "submitted" | "under_review" | "evaluated";
  submittedAt: string;
  files: FileRef[];
  marks?: number | null;
  feedback?: string | null;
  evaluatedAt?: string | null;
  scores: Score[];
  evaluationRevisions: number;
}

export type SubmissionStatus = "not_started" | "overdue" | "closed" | "submitted" | "under_review" | "evaluated";

export const STATUS_LABEL: Record<SubmissionStatus, string> = {
  not_started: "Not started",
  overdue: "Overdue",
  closed: "Closed",
  submitted: "Submitted",
  under_review: "Under review",
  evaluated: "Evaluated",
};
const STATUS_VARIANT: Record<SubmissionStatus, "neutral" | "danger" | "info" | "warning" | "success"> = {
  not_started: "neutral",
  overdue: "danger",
  closed: "neutral",
  submitted: "info",
  under_review: "warning",
  evaluated: "success",
};

export function SubmissionBadge({ status }: { status: SubmissionStatus }) {
  return <Badge variant={STATUS_VARIANT[status]}>{STATUS_LABEL[status]}</Badge>;
}

export const LIFECYCLE_LABEL: Record<Lifecycle, string> = {
  draft: "Draft", scheduled: "Scheduled", published: "Published", closed: "Closed", archived: "Archived",
};
const LIFECYCLE_VARIANT: Record<Lifecycle, "neutral" | "info" | "success" | "warning" | "outline"> = {
  draft: "neutral", scheduled: "info", published: "success", closed: "warning", archived: "outline",
};
export function LifecycleBadge({ status }: { status: Lifecycle }) {
  return <Badge variant={LIFECYCLE_VARIANT[status]}>{LIFECYCLE_LABEL[status]}</Badge>;
}

export const fmtDateTime = (iso?: string | null) =>
  iso ? new Date(iso).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" }) : "—";

/** "2d 4h left" / "5h 10m left" / "3d overdue"; null when there is no deadline. */
export function timeLeft(dueAt?: string | null, now = Date.now()): { text: string; overdue: boolean } | null {
  if (!dueAt) return null;
  const diff = new Date(dueAt).getTime() - now;
  const abs = Math.abs(diff);
  const d = Math.floor(abs / 86_400_000);
  const h = Math.floor((abs % 86_400_000) / 3_600_000);
  const m = Math.floor((abs % 3_600_000) / 60_000);
  const span = d > 0 ? `${d}d ${h}h` : h > 0 ? `${h}h ${m}m` : `${Math.max(m, 1)}m`;
  return diff >= 0 ? { text: `${span} left`, overdue: false } : { text: `${span} overdue`, overdue: true };
}

/** `datetime-local` value (local time) for an ISO instant, and back. */
export function toLocalInput(iso?: string | null): string {
  if (!iso) return "";
  const d = new Date(iso);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}
export const fromLocalInput = (value: string): string | null => (value ? new Date(value).toISOString() : null);

/**
 * Opens/downloads a file through the existing signed-URL flow. `accessPath` is the staff
 * (`/courses/{c}/files/{f}/access`) or learner (`/learn/files/{f}/access`) endpoint; the server
 * re-checks authorisation (including submission scope) every time the URL is used.
 */
export async function openFile(accessPath: string, purpose: "view" | "download" | "preview" = "download") {
  const { data } = await api.post<{ url: string }>(accessPath, { purpose });
  const link = document.createElement("a");
  link.href = data.url;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  link.click();
}

/** Files a browser can show inline (PDF/images) or the server converts to PDF for preview. */
export const PREVIEWABLE = ["pdf", "png", "jpg", "jpeg", "webp", "doc", "docx", "ppt", "pptx", "xls", "xlsx", "txt", "csv"];
