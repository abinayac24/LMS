import { useQuery } from "@tanstack/react-query";
import { ArrowRight, BookOpen, CalendarDays, CheckCircle2, ClipboardCheck, Hourglass, Send } from "lucide-react";
import * as React from "react";
import { Link } from "react-router-dom";
import { ErrorState } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { fmtDateTime, SubmissionBadge, timeLeft, type SubmissionStatus } from "@/features/lms/coursework/courseworkShared";
import { api } from "@/lib/api";
import { P } from "@/lib/permissions";
import { cn } from "@/lib/utils";
import { useAuth } from "@/stores/authStore";

/* ------------------------------------------------------------------ shared pieces */
export function Panel({
  title, action, children, className,
}: { title: string; action?: { to: string; label: string }; children: React.ReactNode; className?: string }) {
  return (
    <section className={cn("overflow-hidden rounded-lg border border-border bg-card shadow-sm", className)}>
      <header className="flex items-center justify-between gap-2 border-b border-border px-4 py-2.5">
        <h2 className="text-sm font-semibold">{title}</h2>
        {action && (
          <Link to={action.to} className="inline-flex items-center gap-1 text-xs font-medium text-primary hover:underline">
            {action.label} <ArrowRight className="size-3" aria-hidden />
          </Link>
        )}
      </header>
      {children}
    </section>
  );
}

export interface StripItem { label: string; value: React.ReactNode; to?: string; hint?: string; tone?: "danger" | "warning"; icon?: React.ComponentType<{ className?: string }> }

/** One bordered card of equal-width metric cells (hairline dividers, no loose tiles). Use 4 or 8 items. */
export function StatStrip({ items, className }: { items: StripItem[]; className?: string }) {
  return (
    <div className={cn("grid grid-cols-2 gap-px overflow-hidden rounded-lg border border-border bg-border shadow-sm sm:grid-cols-4", items.length % 8 === 0 && "xl:grid-cols-8", className)}>
      {items.map((it) => {
        const Icon = it.icon;
        const cell = (
          <div className="flex h-full min-h-[5.5rem] flex-col justify-between gap-1 bg-card px-4 py-3.5 transition-colors group-hover:bg-secondary/50">
            <div className="flex items-center justify-between gap-2">
              <p className="text-xs font-medium leading-tight text-muted-foreground">{it.label}</p>
              {Icon && <Icon className="size-4 shrink-0 text-muted-foreground/70" aria-hidden />}
            </div>
            <div>
              <p className={cn("text-2xl font-semibold leading-none tabular-nums", it.tone === "danger" && "text-danger-text", it.tone === "warning" && "text-warning-text")}>{it.value ?? "—"}</p>
              <p className="mt-1 h-4 truncate text-xs text-muted-foreground">{it.hint ?? "\u00a0"}</p>
            </div>
          </div>
        );
        return it.to
          ? <Link key={it.label} to={it.to} className="group block focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-ring">{cell}</Link>
          : <div key={it.label} className="group">{cell}</div>;
      })}
    </div>
  );
}

/** Section heading used above each dashboard block. */
export function SectionHead({ title, description, icon: Icon, action }: { title: string; description?: string; icon?: React.ComponentType<{ className?: string }>; action?: { to: string; label: string } }) {
  return (
    <div className="flex items-end justify-between gap-3">
      <div className="min-w-0">
        <h2 className="flex items-center gap-2 text-base font-semibold tracking-tight">{Icon && <Icon className="size-4 text-primary" aria-hidden />}{title}</h2>
        {description && <p className="mt-0.5 text-sm text-muted-foreground">{description}</p>}
      </div>
      {action && (
        <Link to={action.to} className="inline-flex shrink-0 items-center gap-1 text-sm font-medium text-primary hover:underline">
          {action.label} <ArrowRight className="size-3.5" aria-hidden />
        </Link>
      )}
    </div>
  );
}

export function Kpi({ label, value, to, hint, tone }: { label: string; value: React.ReactNode; to?: string; hint?: string; tone?: "danger" | "warning" }) {
  const body = (
    <div className="h-full rounded-lg border border-border bg-card px-4 py-3 shadow-sm transition-colors hover:bg-secondary/40">
      <p className="truncate text-xs font-medium text-muted-foreground">{label}</p>
      <p className={cn("mt-0.5 text-2xl font-semibold tabular-nums", tone === "danger" && "text-danger-text", tone === "warning" && "text-warning-text")}>{value ?? "—"}</p>
      {hint && <p className="truncate text-xs text-muted-foreground">{hint}</p>}
    </div>
  );
  return to ? <Link to={to} className="block h-full rounded-lg focus-visible:outline-2 focus-visible:outline-ring">{body}</Link> : body;
}

function Bar({ percent }: { percent: number }) {
  return (
    <div className="h-1.5 w-full overflow-hidden rounded-full bg-muted" role="progressbar" aria-valuenow={percent} aria-valuemin={0} aria-valuemax={100}>
      <div className="h-full rounded-full bg-primary" style={{ width: `${percent}%` }} />
    </div>
  );
}

const Empty = ({ children }: { children: React.ReactNode }) => <p className="px-4 py-6 text-center text-sm text-muted-foreground">{children}</p>;

/* ------------------------------------------------------------------ student */
interface DashCourse {
  id: string; code: string; title: string; status: string; progressPercent: number;
  completedLessons: number; totalLessons: number; nextLessonId?: string | null; lastLessonId?: string | null; lastAccessedAt?: string | null;
}
interface DashAssignment {
  id: string; courseId: string; courseTitle: string; title: string; dueAt?: string | null; maxMarks: number;
  status: SubmissionStatus; lifecycle: string; isLate: boolean; marks?: number | null; attempts: number;
  lastSubmittedAt?: string | null; extended: boolean;
}
interface DashResult { assignmentId: string; title: string; courseTitle: string; marks?: number | null; maxMarks: number; evaluatedAt?: string | null }
interface StudentDash {
  courses: { enrolled: number; notStarted: number; inProgress: number; completed: number; overallPercent: number };
  assignments: { total: number; notStarted: number; pending: number; submitted: number; underReview: number; awaitingEvaluation: number; evaluated: number; overdue: number; closed: number };
  continueLearning?: DashCourse | null;
  recentCourses: DashCourse[];
  upcoming: DashAssignment[];
  overdue: DashAssignment[];
  awaitingEvaluation: DashAssignment[];
  recentResults: DashResult[];
  nextDeadlineAt?: string | null;
}

const resumeLink = (c: DashCourse) =>
  c.nextLessonId ? `/student/learning/${c.id}/lessons/${c.nextLessonId}` : `/student/learning/${c.id}`;

function AssignmentRow({ a }: { a: DashAssignment }) {
  const t = timeLeft(a.dueAt);
  const action = a.status === "evaluated" ? "View result" : a.status === "submitted" || a.status === "under_review" ? "View" : a.attempts > 0 ? "Continue submission" : "Start assignment";
  return (
    <li className="flex flex-wrap items-center gap-x-3 gap-y-1 px-4 py-2.5">
      <div className="min-w-0 flex-1 basis-56">
        <Link to={`/student/assignments/${a.id}`} className="block truncate text-sm font-medium hover:underline">{a.title}</Link>
        <p className="truncate text-xs text-muted-foreground">
          {a.courseTitle} · {a.dueAt ? `Due ${fmtDateTime(a.dueAt)}` : "No deadline"}{a.extended ? " (extended)" : ""}
        </p>
      </div>
      <div className="flex items-center gap-2">
        {t && a.status === "not_started" && <span className={cn("text-xs font-medium", t.overdue ? "text-danger-text" : "text-muted-foreground")}>{t.text}</span>}
        {a.status === "evaluated" && a.marks != null && <span className="text-xs tabular-nums"><strong>{a.marks}</strong>/{a.maxMarks}</span>}
        <SubmissionBadge status={a.status} />
        <Button asChild variant="outline" size="sm"><Link to={`/student/assignments/${a.id}`}>{action}</Link></Button>
      </div>
    </li>
  );
}

export function StudentAcademicDashboard() {
  const q = useQuery({ queryKey: ["/learn/dashboard"], queryFn: async () => (await api.get<StudentDash>("/learn/dashboard")).data });
  if (q.isError) return <ErrorState error={q.error} onRetry={() => q.refetch()} />;
  if (q.isLoading || !q.data) {
    return (
      <div className="space-y-4" aria-busy>
        <div className="grid gap-3 sm:grid-cols-4">{Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-[5.5rem]" />)}</div>
        <Skeleton className="h-64 w-full" />
      </div>
    );
  }
  const d = q.data;
  const a = d.assignments;
  const work = [...d.overdue, ...d.upcoming].slice(0, 4);
  return (
    <div className="space-y-6">
      <StatStrip
        items={[
          { label: "Enrolled courses", value: d.courses.enrolled, to: "/student/learning", hint: d.courses.completed ? `${d.courses.completed} completed` : undefined, icon: BookOpen },
          { label: "Overall progress", value: `${d.courses.overallPercent}%`, to: "/student/learning", hint: "Required lessons", icon: CheckCircle2 },
          { label: "Pending assignments", value: a.pending, to: "/student/assignments", tone: a.overdue > 0 ? "danger" : undefined, hint: a.overdue > 0 ? `${a.overdue} overdue` : "Nothing overdue", icon: Hourglass },
          { label: "Awaiting evaluation", value: a.awaitingEvaluation, to: "/student/assignments", hint: a.evaluated ? `${a.evaluated} evaluated` : undefined, icon: Send },
        ]}
      />
      <div className="grid items-start gap-4 xl:grid-cols-3">
        <div className="space-y-4 xl:col-span-2">
          <Panel title="Continue learning" action={{ to: "/student/learning", label: "My Learning" }}>
            {d.continueLearning ? (
              <div className="flex flex-wrap items-center gap-4 px-4 py-4">
                <div className="min-w-0 flex-1 basis-60 space-y-2">
                  <p className="truncate text-sm font-semibold">{d.continueLearning.title}</p>
                  <Bar percent={d.continueLearning.progressPercent} />
                  <p className="text-xs text-muted-foreground">
                    {d.continueLearning.completedLessons} of {d.continueLearning.totalLessons} lessons · {d.continueLearning.progressPercent}%
                  </p>
                </div>
                <Button asChild size="sm"><Link to={resumeLink(d.continueLearning)}>{d.continueLearning.status === "not_started" ? "Start course" : "Resume"}</Link></Button>
              </div>
            ) : (
              <Empty>{d.courses.enrolled === 0 ? "No courses have been assigned to you yet." : "You have completed every assigned course."}</Empty>
            )}
          </Panel>
          <Panel title="Assignments needing attention" action={{ to: "/student/assignments", label: "All assignments" }}>
            {work.length === 0 ? <Empty>No upcoming or overdue assignments.</Empty> : (
              <ul className="divide-y divide-border">{work.map((x) => <AssignmentRow key={x.id} a={x} />)}</ul>
            )}
          </Panel>
        </div>
        <div className="space-y-4">
          <Panel title="Recent results" action={{ to: "/student/assignments", label: "View all" }}>
            {d.recentResults.length === 0 ? <Empty>No evaluated assignments yet.</Empty> : (
              <ul className="divide-y divide-border">
                {d.recentResults.slice(0, 3).map((r) => (
                  <li key={r.assignmentId}>
                    <Link to={`/student/assignments/${r.assignmentId}`} className="flex items-center justify-between gap-3 px-4 py-2.5 hover:bg-secondary/40">
                      <span className="min-w-0">
                        <span className="block truncate text-sm font-medium">{r.title}</span>
                        <span className="block truncate text-xs text-muted-foreground">{r.courseTitle}</span>
                      </span>
                      <Badge variant="success" className="tabular-nums">{r.marks ?? "—"}/{r.maxMarks}</Badge>
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </Panel>
          <Link to="/student/calendar" className="flex items-center justify-between gap-3 rounded-lg border border-border bg-card px-4 py-3 text-sm shadow-sm hover:bg-secondary/40">
            <span className="flex items-center gap-2 font-medium"><CalendarDays className="size-4 text-primary" aria-hidden /> Academic calendar</span>
            <span className="truncate text-xs text-muted-foreground">
              {d.nextDeadlineAt ? `Next: ${fmtDateTime(d.nextDeadlineAt)}` : "No upcoming deadlines"}
            </span>
          </Link>
        </div>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ staff */
interface StaffDeadline { assignmentId: string; courseId: string; courseTitle: string; title: string; dueAt: string; extended: boolean; enrolled: number; submitted: number; pendingEvaluation: number }
interface StaffDash {
  stats: {
    coursesInScope: number; publishedCourses: number; activeAssignments: number; scheduledAssignments: number; eligibleStudents: number;
    pendingSubmissions: number; awaitingEvaluation: number; evaluated: number; lateSubmissions: number;
  };
  upcomingDeadlines: StaffDeadline[];
  needsEvaluation: StaffDeadline[];
  courseCompletion: { courseId: string; code: string; title: string; enrolled: number; notStarted: number; inProgress: number; completed: number; completionPercent: number }[];
  truncated: boolean;
}

/** Academic operations for the courses/students the caller's role covers (the API scopes everything). */
export function StaffAcademicOverview() {
  const can = useAuth((s) => s.session?.permissions ?? []);
  const allowed = can.includes(P.COURSE_VIEW);
  const manage = can.includes(P.COURSE_CONTENT_MANAGE);
  const q = useQuery({ queryKey: ["/coursework/dashboard"], enabled: allowed, queryFn: async () => (await api.get<StaffDash>("/coursework/dashboard")).data });
  if (!allowed) return null;
  if (q.isError) return <ErrorState error={q.error} onRetry={() => q.refetch()} />;
  if (q.isLoading || !q.data) return <div className="space-y-3" aria-busy><Skeleton className="h-20 w-full" /><Skeleton className="h-48 w-full" /></div>;
  const { stats: s, upcomingDeadlines, needsEvaluation } = q.data;
  const submissions = (x: StaffDeadline) => (manage ? `/app/lms/courses/${x.courseId}/assignments/${x.assignmentId}/submissions` : `/app/lms/courses/${x.courseId}/assignments`);

  const list = (rows: StaffDeadline[], empty: string) =>
    rows.length === 0 ? <Empty>{empty}</Empty> : (
      <ul className="divide-y divide-border">
        {rows.map((x) => (
          <li key={x.assignmentId}>
            <Link to={submissions(x)} className="flex items-center justify-between gap-3 px-4 py-2.5 hover:bg-secondary/40">
              <span className="min-w-0">
                <span className="block truncate text-sm font-medium">{x.title}</span>
                <span className="block truncate text-xs text-muted-foreground">{x.courseTitle} · Due {fmtDateTime(x.dueAt)}{x.extended ? " (extended)" : ""}</span>
              </span>
              <span className="shrink-0 text-right text-xs tabular-nums text-muted-foreground">
                {x.submitted}/{x.enrolled} submitted
                {x.pendingEvaluation > 0 && <span className="block font-medium text-warning-text">{x.pendingEvaluation} to evaluate</span>}
              </span>
            </Link>
          </li>
        ))}
      </ul>
    );

  return (
    <section aria-labelledby="academic-ops" className="space-y-4">
      <SectionHead
        title="Academic operations" icon={ClipboardCheck}
        description="Coursework status across the courses and students your role covers."
        action={{ to: "/app/lms/calendar", label: "Coursework calendar" }}
      />
      <StatStrip
        items={[
          { label: "Published courses", value: s.publishedCourses, to: "/app/lms/courses", icon: CheckCircle2 },
          { label: "Active assignments", value: s.activeAssignments, to: "/app/lms/courses", hint: s.scheduledAssignments ? `${s.scheduledAssignments} scheduled` : undefined, icon: ClipboardCheck },
          { label: "Pending submissions", value: s.pendingSubmissions, hint: s.lateSubmissions ? `${s.lateSubmissions} late` : undefined, tone: s.lateSubmissions > 0 ? "danger" : undefined, icon: Hourglass },
          { label: "To evaluate", value: s.awaitingEvaluation, tone: s.awaitingEvaluation > 0 ? "warning" : undefined, icon: Send },
        ]}
      />
      {q.data.truncated && <p className="text-xs text-muted-foreground">Showing the first 100 published courses in your scope.</p>}
      <div className="grid items-start gap-4 lg:grid-cols-2">
        <Panel title="Upcoming assignment deadlines" action={{ to: "/app/lms/calendar", label: "Calendar" }}>{list(upcomingDeadlines.slice(0, 3), "No upcoming deadlines.")}</Panel>
        <Panel title="Submissions requiring evaluation">{list(needsEvaluation.slice(0, 3), "Nothing is waiting for evaluation.")}</Panel>
      </div>
    </section>
  );
}
