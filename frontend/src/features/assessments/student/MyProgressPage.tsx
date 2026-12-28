import { useQuery } from "@tanstack/react-query";

import { Link } from "react-router-dom";
import { PageHeader } from "@/components/app/Common";
import { EmptyState, ErrorState } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { fmtDateTime } from "@/features/lms/coursework/courseworkShared";
import { api } from "@/lib/api";
import { TYPE_LABEL } from "./studentTypes";

interface DashCourse { id: string; code: string; title: string; progressPercent: number; completedLessons: number; totalLessons: number }
interface Dash {
  courses: { enrolled: number; notStarted: number; inProgress: number; completed: number; overallPercent: number };
  assignments: { total: number; pending: number; awaitingEvaluation: number; evaluated: number; overdue: number };
  recentCourses: DashCourse[];
}
interface Item {
  assessmentId: string; title: string; atype: string; courseTitle?: string | null; attempts: number;
  latestAttemptId: string; latestStatus: string; bestScore?: number | null; totalMarks: number;
  bestPercent?: number | null; passed?: boolean | null; pendingManual: number; lastSubmittedAt?: string | null;
}
interface AProgress {
  summary: { offered: number; attempted: number; notAttempted: number; passed: number; failed: number; awaitingGrading: number; averagePercent?: number | null };
  items: Item[];
}

function Stat({ label, value, hint }: { label: string; value: string; hint?: string }) {
  return (
    <div className="rounded-lg border border-border bg-card p-3">
      <dt className="text-xs text-muted-foreground">{label}</dt>
      <dd className="text-2xl font-semibold tabular-nums">{value}</dd>
      {hint && <p className="text-xs text-muted-foreground">{hint}</p>}
    </div>
  );
}

function Bar({ percent }: { percent: number }) {
  return (
    <div className="h-1.5 w-full overflow-hidden rounded-full bg-secondary" role="progressbar" aria-valuenow={percent} aria-valuemin={0} aria-valuemax={100}>
      <div className="h-full rounded-full bg-primary" style={{ width: `${Math.min(100, Math.max(0, percent))}%` }} />
    </div>
  );
}

/** My Progress: lessons, assignments and assessment results in one place (all figures are the student's own). */
export function MyProgressPage() {
  const dash = useQuery({ queryKey: ["/learn/dashboard"], queryFn: async () => (await api.get<Dash>("/learn/dashboard")).data });
  const prog = useQuery({ queryKey: ["/learn/assessment-progress"], queryFn: async () => (await api.get<AProgress>("/learn/assessment-progress")).data });

  if (dash.isError) return <ErrorState error={dash.error} onRetry={() => void dash.refetch()} />;
  if (prog.isError) return <ErrorState error={prog.error} onRetry={() => void prog.refetch()} />;
  if (dash.isLoading || prog.isLoading || !dash.data || !prog.data) return <Skeleton className="h-64 w-full" />;
  const d = dash.data;
  const s = prog.data.summary;

  return (
    <div className="space-y-6">
      <PageHeader title="My Progress" description="Your lessons, assignments and assessment results." />

      <section aria-labelledby="pg-learning" className="space-y-3">
        <h2 id="pg-learning" className="text-base font-semibold">Learning</h2>
        <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          <Stat label="Courses" value={String(d.courses.enrolled)} hint={`${d.courses.completed} completed`} />
          <Stat label="Overall progress" value={`${d.courses.overallPercent}%`} />
          <Stat label="Assignments pending" value={String(d.assignments.pending)} hint={d.assignments.overdue ? `${d.assignments.overdue} overdue` : undefined} />
          <Stat label="Assignments evaluated" value={String(d.assignments.evaluated)} hint={`${d.assignments.awaitingEvaluation} awaiting review`} />
        </dl>
        {d.recentCourses.length > 0 && (
          <ul className="divide-y divide-border rounded-lg border border-border bg-card">
            {d.recentCourses.map((c) => (
              <li key={c.id} className="flex items-center gap-4 px-4 py-2.5">
                <div className="min-w-0 flex-1">
                  <Link to={`/student/learning/${c.id}`} className="block truncate text-sm font-medium hover:underline">{c.title}</Link>
                  <p className="text-xs text-muted-foreground">{c.completedLessons}/{c.totalLessons} lessons</p>
                </div>
                <div className="w-40"><Bar percent={c.progressPercent} /></div>
                <span className="w-10 text-right text-xs tabular-nums">{c.progressPercent}%</span>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section aria-labelledby="pg-assess" className="space-y-3">
        <h2 id="pg-assess" className="text-base font-semibold">Assessments</h2>
        <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          <Stat label="Attempted" value={`${s.attempted} / ${s.offered}`} hint={s.notAttempted ? `${s.notAttempted} not attempted` : undefined} />
          <Stat label="Average score" value={s.averagePercent != null ? `${s.averagePercent}%` : "—"} hint="best attempt of each" />
          <Stat label="Passed" value={String(s.passed)} hint={s.failed ? `${s.failed} not passed` : undefined} />
          <Stat label="Awaiting grading" value={String(s.awaitingGrading)} />
        </dl>
        {prog.data.items.length === 0 ? (
          <EmptyState title="No assessment results yet" description="Results appear here after you finish an assessment." />
        ) : (
          <div className="rounded-lg border border-border bg-card">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Assessment</TableHead><TableHead>Attempts</TableHead><TableHead>Best score</TableHead><TableHead>Result</TableHead><TableHead>Last submitted</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {prog.data.items.map((i) => (
                  <TableRow key={i.assessmentId}>
                    <TableCell>
                      <Link to={`/student/assessments/attempt/${i.latestAttemptId}/result`} className="font-medium hover:underline">{i.title}</Link>
                      <p className="text-xs text-muted-foreground">{TYPE_LABEL[i.atype] ?? i.atype}{i.courseTitle ? ` · ${i.courseTitle}` : ""}</p>
                    </TableCell>
                    <TableCell className="tabular-nums">{i.attempts}</TableCell>
                    <TableCell className="tabular-nums">
                      {i.bestScore != null ? <>{i.bestScore} / {i.totalMarks} <span className="text-xs text-muted-foreground">({i.bestPercent}%)</span></> : "—"}
                    </TableCell>
                    <TableCell>
                      {i.pendingManual > 0 ? <Badge variant="warning">Awaiting grading</Badge>
                        : i.latestStatus === "terminated" && i.passed == null ? <Badge variant="danger">Terminated</Badge>
                        : i.passed == null ? <span className="text-xs text-muted-foreground">—</span>
                        : <Badge variant={i.passed ? "success" : "danger"}>{i.passed ? "Passed" : "Not passed"}</Badge>}
                    </TableCell>
                    <TableCell className="text-xs text-muted-foreground">{i.lastSubmittedAt ? fmtDateTime(i.lastSubmittedAt) : "—"}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        )}
      </section>
    </div>
  );
}
