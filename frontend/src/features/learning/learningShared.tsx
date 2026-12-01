import { CheckCircle2, Circle, FileText, Film, Link2, type LucideIcon, AlignLeft } from "lucide-react";
import type { LessonType, Resource } from "@/features/lms/builder/builderTypes";
import { cn } from "@/lib/utils";

/** Shapes returned by the learner API (`/learn/...`): published content only. */
export interface LearnCourse {
  id: string;
  code: string;
  title: string;
  summary?: string | null;
  description?: string | null;
  categoryName?: string | null;
  thumbnailUrl?: string | null;
  duration?: string | null;
  instructors: string[];
  totalLessons: number;
  completedLessons: number;
  progressPercent: number;
  /** Resume target: last opened lesson, else first uncompleted required lesson; null once completed. */
  nextLessonId?: string | null;
  lastLessonId?: string | null;
  lastAccessedAt?: string | null;
  started: boolean;
  status: CourseStatus;
  completedAt?: string | null;
}

export type CourseStatus = "not_started" | "in_progress" | "completed";

/** Required-lesson counts the API returns for a module or section. */
export interface LessonCounts {
  completedLessons: number;
  totalLessons: number;
  progressPercent: number;
}

export interface LearnLessonItem {
  id: string;
  title: string;
  lessonType: LessonType;
  durationMinutes?: number | null;
  isRequired: boolean;
  completed: boolean;
}

export interface LearnSection extends LessonCounts {
  id: string;
  title: string;
  description?: string | null;
  lessons: LearnLessonItem[];
}

export interface LearnModule extends LessonCounts {
  id: string;
  title: string;
  description?: string | null;
  lessons: LearnLessonItem[];
  sections: LearnSection[];
}

export interface LearnCourseDetail extends LearnCourse {
  learningObjectives: string[];
  modules: LearnModule[];
}

export interface LearnLesson {
  id: string;
  courseId: string;
  title: string;
  lessonType: LessonType;
  bodyMarkdown: string;
  durationMinutes?: number | null;
  isRequired: boolean;
  completed: boolean;
  resources: Resource[];
}

export interface Completion {
  lessonId: string;
  completed: boolean;
  completedLessons: number;
  totalLessons: number;
  progressPercent: number;
  status: CourseStatus;
  completedAt?: string | null;
}

export const LESSON_ICON: Record<LessonType, LucideIcon> = {
  text: AlignLeft,
  document: FileText,
  video: Film,
  link: Link2,
};

/** Reading order: loose lessons first, then each section's lessons (matches the API). */
export function flattenLessons(modules: LearnModule[]): LearnLessonItem[] {
  return modules.flatMap((m) => [...m.lessons, ...m.sections.flatMap((s) => s.lessons)]);
}

export function formatMinutes(min?: number | null): string | null {
  if (!min) return null;
  return min >= 60 ? `${Math.floor(min / 60)} h ${min % 60 ? `${min % 60} min` : ""}`.trim() : `${min} min`;
}

export function CompletionIcon({ done, className }: { done: boolean; className?: string }) {
  return done ? (
    <CheckCircle2 className={cn("size-4 shrink-0 text-success-text", className)} aria-label="Completed" />
  ) : (
    <Circle className={cn("size-4 shrink-0 text-muted-foreground", className)} aria-label="Not completed" />
  );
}

export function ProgressBar({ percent, label }: { percent: number; label?: string }) {
  return (
    <div
      role="progressbar" aria-valuenow={percent} aria-valuemin={0} aria-valuemax={100}
      aria-label={label ?? "Course progress"} className="h-2 w-full overflow-hidden rounded-full bg-muted"
    >
      <div className="h-full rounded-full bg-primary transition-all" style={{ width: `${percent}%` }} />
    </div>
  );
}
