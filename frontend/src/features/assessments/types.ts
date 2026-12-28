export type QuestionType =
  | "single_mcq" | "multi_mcq" | "true_false" | "fill_blank" | "short_answer" | "descriptive";

export const QUESTION_TYPES: { value: QuestionType; label: string; hint: string }[] = [
  { value: "single_mcq", label: "Single choice (MCQ)", hint: "One correct option." },
  { value: "multi_mcq", label: "Multiple select", hint: "One or more correct options." },
  { value: "true_false", label: "True / False", hint: "A statement that is true or false." },
  { value: "fill_blank", label: "Fill in the blanks", hint: "Mark each blank with ___ in the question." },
  { value: "short_answer", label: "Short answer", hint: "Graded against accepted answers." },
  { value: "descriptive", label: "Descriptive / Essay", hint: "Graded manually by faculty." },
];

export const typeLabel = (t: string) => QUESTION_TYPES.find((x) => x.value === t)?.label ?? t;

export interface Bank {
  id: string;
  name: string;
  description?: string | null;
  courseId?: string | null;
  status: "active" | "archived";
  questionCount: number;
  version: number;
  updatedAt: string;
}

export interface StaffQuestion {
  id: string;
  bankId: string;
  status: "active" | "archived";
  version: number;
  versionNo: number;
  qtype: QuestionType;
  stem: string;
  passage?: string | null;
  difficulty: "easy" | "medium" | "hard";
  topic?: string | null;
  tags: string[];
  marks: number;
  options: string[];
  key: {
    correct?: number[];
    answers?: string[][];
    caseSensitive?: boolean;
    numeric?: boolean;
    tolerance?: number;
    rubric?: string;
  };
  explanation?: string | null;
  updatedAt: string;
}

// ---------------------------------------------------------------------------- Phase 2: authoring
export type AssessmentStatus = "draft" | "published" | "closed" | "archived";
export type Calculator = "off" | "basic" | "scientific";
export type ReviewPolicy = "score_only" | "after_deadline" | "immediately";

export interface Proctoring {
  enabled: boolean;
  fullscreen: boolean;
  blockClipboard: boolean;
  blockContextMenu: boolean;
  detectTabSwitch: boolean;
  maxViolations: number;
}

export interface Preset {
  atype: string;
  label: string;
  hint: string;
  defaults: {
    durationMinutes: number | null;
    maxAttempts: number;
    passPercent: number | null;
    negativeMarking: number;
    calculator: Calculator;
    shuffleQuestions: boolean;
    shuffleOptions: boolean;
    allowBackSections?: boolean;
    reviewPolicy: ReviewPolicy;
    proctoring: Proctoring;
  };
}

export interface AssessmentSummary {
  id: string;
  title: string;
  atype: string;
  status: AssessmentStatus;
  courseId?: string | null;
  courseTitle?: string | null;
  openAt?: string | null;
  closeAt?: string | null;
  durationMinutes?: number | null;
  questionCount: number;
  totalMarks: number;
  audienceCount: number;
  /** Attempts any student has started (blocks unpublish and delete). */
  attemptCount?: number;
  version: number;
  updatedAt: string;
}

export interface AssessmentItem {
  id: string;
  kind: "fixed" | "pool";
  questionId?: string | null;
  stem?: string | null;
  qtype?: string | null;
  difficulty?: string | null;
  inactive: boolean;
  pinned: boolean;
  marks: number;
  marksOverride?: number | null;
  bankId?: string | null;
  bankName?: string | null;
  pickCount?: number | null;
  poolDifficulty?: string | null;
  poolTags: string[];
  poolQtype?: string | null;
  eligible?: number | null;
  total: number;
  /** Seconds allowed per question (for a pool: each picked question). null = no per-question timer. */
  timeLimitSeconds?: number | null;
}

export interface AssessmentSectionData {
  id: string;
  title: string;
  instructions?: string | null;
  /** Minutes allowed for the whole section. null = no section timer. */
  timeLimitMinutes?: number | null;
  /** Per-question-timed section: students may return to earlier questions while they still have time. */
  allowBackQuestions?: boolean;
  items: AssessmentItem[];
}

export interface AssessmentDetail extends AssessmentSummary {
  instructions?: string | null;
  maxAttempts: number;
  passPercent?: number | null;
  negativeMarking: number;
  calculator: Calculator;
  shuffleQuestions: boolean;
  shuffleOptions: boolean;
  /** Timed assessment: students may return to an earlier section while it still has time. */
  allowBackSections?: boolean;
  reviewPolicy: ReviewPolicy;
  proctoring: Proctoring;
  publishedAt?: string | null;
  sections: AssessmentSectionData[];
  audience: {
    batchIds: string[];
    sectionIds: string[];
    batches: { id: string; name: string; status: string }[];
    sections: { id: string; name: string; status: string }[];
  };
  issues: string[];
}

export const STATUS_LABEL: Record<AssessmentStatus, string> = {
  draft: "Draft", published: "Published", closed: "Closed", archived: "Archived",
};

export const REVIEW_LABEL: Record<ReviewPolicy, string> = {
  score_only: "Score only (never show answers)",
  after_deadline: "Show answers after the assessment closes",
  immediately: "Show answers right after submitting",
};

// ---------------------------------------------------------------------------- Phase 6: bulk import
export interface ImportCounts {
  needsReview: number; ready: number; withErrors: number; approved: number; rejected: number;
}

export interface ImportBatch {
  id: string;
  bankId: string;
  source: "pdf" | "csv" | "xlsx" | "ai";
  filename: string;
  total: number;
  warnings: string[];
  counts: ImportCounts;
  createdAt: string;
  replayed?: boolean;
}

export interface DraftPayload {
  qtype: QuestionType;
  stem: string;
  passage?: string | null;
  difficulty?: "easy" | "medium" | "hard";
  topic?: string | null;
  tags?: string[];
  marks?: number;
  options?: string[];
  correct?: number[];
  answers?: string[][];
  caseSensitive?: boolean;
  numeric?: boolean;
  tolerance?: number;
  explanation?: string | null;
  rubric?: string | null;
}

export interface QuestionDraftRow {
  id: string;
  position: number;
  sourceRef?: string | null;
  payload: DraftPayload;
  confidence: number;
  warnings: string[];
  errors: string[];
  status: "needs_review" | "approved" | "rejected";
  questionId?: string | null;
}

export interface ImportDetail extends ImportBatch {
  drafts: QuestionDraftRow[];
}
