export type LearnState = "in_progress" | "available" | "upcoming" | "completed" | "missed";

export interface AttemptBrief {
  id: string;
  attemptNo: number;
  status: "in_progress" | "submitted" | "auto_submitted" | "terminated" | "graded";
  score?: number | null;
  totalMarks: number;
  percent?: number | null;
  passed?: boolean | null;
  pendingManual: number;
  startedAt: string;
  submittedAt?: string | null;
}

export interface LearnAssessment {
  id: string;
  title: string;
  atype: string;
  courseId?: string | null;
  courseCode?: string | null;
  courseTitle?: string | null;
  state: LearnState;
  openAt?: string | null;
  closeAt?: string | null;
  durationMinutes?: number | null;
  maxAttempts: number;
  attemptsUsed: number;
  inProgressAttemptId?: string | null;
  latest?: AttemptBrief | null;
}

export interface LearnAssessmentDetail extends LearnAssessment {
  instructions?: string | null;
  calculator: "off" | "basic" | "scientific";
  passPercent?: number | null;
  negativeMarking: number;
  questionCount: number;
  totalMarks: number;
  reviewPolicy: "score_only" | "after_deadline" | "immediately";
  proctoring: Record<string, unknown>;
  attempts: AttemptBrief[];
}

export interface LearnOption { position: number; text: string }
export interface LearnQuestion {
  id: string;
  qtype: "single_mcq" | "multi_mcq" | "true_false" | "fill_blank" | "short_answer" | "descriptive";
  stem: string;
  passage?: string | null;
  marks: number;
  options: LearnOption[];
  blankCount: number;
  /** Timed assessments only: seconds allowed for this question. */
  timeLimitSec?: number | null;
  /** Not opened yet: the server sends no content. */
  hidden?: boolean;
  /** Time is up: the server sends no content. */
  locked?: boolean;
}
export interface LearnSection {
  id: string;
  title: string;
  instructions?: string | null;
  questions: LearnQuestion[];
  timeLimitSec?: number | null;
  /** active = furthest reached; open = an earlier section that can still be revisited. */
  state?: "active" | "open" | "locked" | "upcoming";
  /** Question-timed section: earlier questions stay open after Next until their own time is up. */
  backQuestions?: boolean;
}

/** Where the student is in a timed assessment, as derived by the server. */
export interface AttemptTiming {
  timed: boolean;
  finished: boolean;
  activeSectionId?: string | null;
  sectionDeadlineAt?: string | null;
  activeQuestionId?: string | null;
  questionDeadlineAt?: string | null;
  lockedSectionIds: string[];
  lockedQuestionIds: string[];
  /** Earlier sections may be revisited while they still have time. */
  backSections?: boolean;
  /** Every section the student may work in now (the active one plus revisitable earlier ones). */
  openSectionIds?: string[];
  /** Own clocks of every open section / question (id -> ISO time). */
  sectionDeadlines?: Record<string, string>;
  questionDeadlines?: Record<string, string>;
  /** Section id -> its newest opened question (Next on it opens the following one). */
  frontierQuestions?: Record<string, string>;
}

export type AnswerValue = { choice?: number[]; blanks?: string[]; text?: string };
export interface SavedAnswer { answer: AnswerValue; marked: boolean }

export interface AttemptState {
  id: string;
  assessmentId: string;
  title: string;
  status: AttemptBrief["status"];
  attemptNo: number;
  startedAt: string;
  deadlineAt: string;
  serverNow: string;
  durationMinutes?: number | null;
  calculator: "off" | "basic" | "scientific";
  proctoring: Record<string, unknown>;
  violationCount?: number;
  sections: LearnSection[];
  answers: Record<string, SavedAnswer>;
  timing?: AttemptTiming;
}

export interface ReviewQuestion {
  questionId: string;
  section: string;
  qtype: LearnQuestion["qtype"];
  stem: string;
  passage?: string | null;
  options: LearnOption[];
  yourAnswer: AnswerValue;
  correctAnswer: { correct?: number[]; answers?: string[][] };
  explanation?: string | null;
  marks: number;
  maxMarks: number;
  isCorrect?: boolean | null;
  pendingManual: boolean;
}

export interface AttemptResult {
  attemptId: string;
  assessmentId: string;
  title: string;
  attemptNo: number;
  status: AttemptBrief["status"];
  submitReason?: string | null;
  score?: number | null;
  totalMarks: number;
  percent?: number | null;
  passed?: boolean | null;
  passPercent?: number | null;
  pendingManual: number;
  violationCount?: number;
  submittedAt?: string | null;
  sections: { title: string; score: number; maxMarks: number }[];
  reviewPolicy: string;
  reviewAvailable: boolean;
  reviewOpensAt?: string | null;
  review?: ReviewQuestion[] | null;
}

export const TYPE_LABEL: Record<string, string> = {
  practice_quiz: "Practice quiz", graded_quiz: "Graded quiz", timed_test: "Timed test",
  examination: "Examination", aptitude: "Aptitude test", reasoning: "Reasoning",
  grammar: "Grammar", module_assessment: "Module assessment", final_assessment: "Final assessment",
  competency: "Competency",
};

export const isAnswered = (a?: AnswerValue): boolean =>
  !!a && ((a.choice?.length ?? 0) > 0 || (a.blanks ?? []).some((b) => b.trim() !== "") || (a.text ?? "").trim() !== "");

/** "1h 05m" / "12:05" style remaining time. */
export function fmtClock(ms: number): string {
  const s = Math.max(0, Math.ceil(ms / 1000));
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const sec = s % 60;
  const mm = String(m).padStart(2, "0");
  const ss = String(sec).padStart(2, "0");
  return h > 0 ? `${h}:${mm}:${ss}` : `${mm}:${ss}`;
}
