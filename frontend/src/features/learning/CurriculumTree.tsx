import { CheckCircle2, ChevronDown, ChevronRight } from "lucide-react";
import * as React from "react";
import { Link } from "react-router-dom";
import {
  CompletionIcon, LESSON_ICON, formatMinutes, type LearnLessonItem, type LearnModule, type LessonCounts,
} from "@/features/learning/learningShared";
import { LESSON_TYPE_LABEL } from "@/features/lms/builder/builderTypes";
import { cn } from "@/lib/utils";

function LessonRow({
  lesson, courseId, current, onNavigate, compact, readOnly,
}: {
  lesson: LearnLessonItem; courseId: string; current?: string; onNavigate?: () => void; compact?: boolean; readOnly?: boolean;
}) {
  const Icon = LESSON_ICON[lesson.lessonType];
  const active = current === lesson.id;
  const minutes = formatMinutes(lesson.durationMinutes);
  const rowClass = cn(
    "flex items-start gap-2.5 rounded-md px-2.5 py-2 text-sm transition-colors",
    active ? "bg-accent font-medium text-accent-foreground" : !readOnly && "hover:bg-secondary",
  );
  const body = (
    <>
        <CompletionIcon done={lesson.completed} className="mt-0.5" />
        <span className="min-w-0 flex-1">
          <span className="block leading-snug">{lesson.title}</span>
          <span className="mt-0.5 flex items-center gap-1.5 text-xs text-muted-foreground">
            <Icon className="size-3" aria-hidden />
            {LESSON_TYPE_LABEL[lesson.lessonType]}
            {minutes && <span>· {minutes}</span>}
            {!compact && !lesson.isRequired && <span>· Optional</span>}
          </span>
        </span>
    </>
  );
  return (
    <li>
      {readOnly ? (
        <div className={rowClass} aria-current={active ? "true" : undefined}>{body}</div>
      ) : (
        <Link
          to={`/student/learning/${courseId}/lessons/${lesson.id}`}
          onClick={onNavigate}
          aria-current={active ? "page" : undefined}
          className={rowClass}
        >
          {body}
        </Link>
      )}
    </li>
  );
}

function Group({
  id, title, open, onToggle, counts, level, children,
}: {
  id: string; title: string; open: boolean; onToggle: () => void; counts: LessonCounts; level: "module" | "section";
  children: React.ReactNode;
}) {
  const Chevron = open ? ChevronDown : ChevronRight;
  return (
    <div className={level === "section" ? "ml-3 border-l border-border pl-2" : ""}>
      <button
        type="button" onClick={onToggle} aria-expanded={open} aria-controls={`grp-${id}`}
        className={cn(
          "flex w-full items-center gap-2 rounded-md px-2 py-2 text-left hover:bg-secondary",
          level === "module" ? "text-sm font-semibold" : "text-sm font-medium",
        )}
      >
        <Chevron className="size-4 shrink-0 text-muted-foreground" aria-hidden />
        <span className="min-w-0 flex-1 truncate">{title}</span>
        {counts.totalLessons > 0 && counts.completedLessons === counts.totalLessons ? (
          <span className="flex shrink-0 items-center gap-1 text-xs font-normal text-success-text">
            <CheckCircle2 className="size-3.5" aria-hidden /> Done
          </span>
        ) : (
          <span
            className="shrink-0 text-xs font-normal text-muted-foreground"
            title={`${counts.progressPercent}% of required lessons`}
            aria-label={`${counts.completedLessons} of ${counts.totalLessons} required lessons complete`}
          >
            {counts.completedLessons}/{counts.totalLessons} · {counts.progressPercent}%
          </span>
        )}
      </button>
      <div id={`grp-${id}`} hidden={!open}>{children}</div>
    </div>
  );
}

/**
 * Course → Modules → Sections → Lessons, with expand/collapse, completion marks and the current
 * lesson highlighted. The module/section holding the current lesson starts open.
 */
export function CurriculumTree({
  courseId, modules, current, onNavigate, compact, readOnly,
}: {
  courseId: string; modules: LearnModule[]; current?: string; onNavigate?: () => void; compact?: boolean;
  /** Staff progress view: lessons are shown with their completion but are not links. */
  readOnly?: boolean;
}) {
  const containing = React.useMemo(() => {
    const ids = new Set<string>();
    for (const m of modules) {
      if (m.lessons.some((l) => l.id === current)) ids.add(m.id);
      for (const s of m.sections) if (s.lessons.some((l) => l.id === current)) { ids.add(m.id); ids.add(s.id); }
    }
    return ids;
  }, [modules, current]);
  const [closed, setClosed] = React.useState<Set<string>>(new Set());
  const [opened, setOpened] = React.useState<Set<string>>(new Set());
  const isOpen = (id: string, defaultOpen: boolean) =>
    opened.has(id) ? true : closed.has(id) ? false : containing.size ? containing.has(id) : defaultOpen;
  const toggle = (id: string, defaultOpen: boolean) => {
    const open = isOpen(id, defaultOpen);
    const flip = (set: React.Dispatch<React.SetStateAction<Set<string>>>, add: boolean) =>
      set((prev) => { const next = new Set(prev); if (add) next.add(id); else next.delete(id); return next; });
    flip(setOpened, !open);
    flip(setClosed, open);
  };

  if (modules.length === 0) {
    return <p className="px-2 py-3 text-sm text-muted-foreground">No lessons have been published yet.</p>;
  }
  return (
    <nav aria-label="Course curriculum" className="space-y-1">
      {modules.map((m, mi) => {
        return (
          <Group
            key={m.id} id={m.id} title={m.title} level="module" counts={m}
            open={isOpen(m.id, mi === 0)} onToggle={() => toggle(m.id, mi === 0)}
          >
            <ul className="space-y-0.5">
              {m.lessons.map((l) => (
                <LessonRow key={l.id} lesson={l} courseId={courseId} current={current} onNavigate={onNavigate} compact={compact} readOnly={readOnly} />
              ))}
            </ul>
            {m.sections.map((s) => (
              <Group
                key={s.id} id={s.id} title={s.title} level="section" counts={s}
                open={isOpen(s.id, true)} onToggle={() => toggle(s.id, true)}
              >
                <ul className="space-y-0.5">
                  {s.lessons.map((l) => (
                    <LessonRow key={l.id} lesson={l} courseId={courseId} current={current} onNavigate={onNavigate} compact={compact} readOnly={readOnly} />
                  ))}
                </ul>
              </Group>
            ))}
          </Group>
        );
      })}
    </nav>
  );
}
