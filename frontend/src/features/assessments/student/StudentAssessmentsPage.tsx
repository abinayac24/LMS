import { useQuery } from "@tanstack/react-query";
import { ArrowRight, CalendarClock, CheckCircle2, Clock, LayoutGrid, PlayCircle, Trophy } from "lucide-react";
import * as React from "react";
import { Link } from "react-router-dom";
import { PageHeader } from "@/components/app/Common";
import { EmptyState, ErrorState } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { fmtDateTime } from "@/features/lms/coursework/courseworkShared";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";
import { TYPE_LABEL, type LearnAssessment } from "./studentTypes";

type Tab = "overview" | "available" | "upcoming" | "in_progress" | "completed" | "results";

const hasResult = (a: LearnAssessment) => !!a.latest;

const TABS: { id: Tab; label: string; icon: typeof LayoutGrid; empty: string; match: (a: LearnAssessment) => boolean }[] = [
  { id: "overview", label: "Overview", icon: LayoutGrid, empty: "You have no assessments yet.", match: () => true },
  { id: "available", label: "Available", icon: PlayCircle, empty: "Nothing is open for you right now.", match: (a) => a.state === "available" },
  { id: "upcoming", label: "Upcoming", icon: CalendarClock, empty: "No assessments are scheduled.", match: (a) => a.state === "upcoming" },
  { id: "in_progress", label: "In progress", icon: Clock, empty: "You have no attempt in progress.", match: (a) => a.state === "in_progress" },
  { id: "completed", label: "Completed", icon: CheckCircle2, empty: "You have not completed any assessment yet.", match: (a) => a.state === "completed" || a.state === "missed" },
  { id: "results", label: "Results", icon: Trophy, empty: "Results appear here after you submit an attempt.", match: hasResult },
];

function when(a: LearnAssessment): string {
  if (a.state === "upcoming") return `Opens ${fmtDateTime(a.openAt)}`;
  if (a.state === "missed") return a.closeAt ? `Closed ${fmtDateTime(a.closeAt)}` : "Closed";
  if (a.closeAt) return `Closes ${fmtDateTime(a.closeAt)}`;
  return "No closing date";
}

const STATE_BADGE: Record<string, { label: string; variant: "info" | "success" | "warning" | "neutral" | "danger" }> = {
  available: { label: "Available", variant: "success" },
  upcoming: { label: "Upcoming", variant: "info" },
  in_progress: { label: "In progress", variant: "warning" },
  completed: { label: "Completed", variant: "neutral" },
  missed: { label: "Missed", variant: "danger" },
};

function Row({ a, tab }: { a: LearnAssessment; tab: Tab }) {
  const badge = STATE_BADGE[a.state];
  const latest = a.latest;
  const showResult = tab === "results" && latest;
  const to = showResult ? `/student/assessments/attempt/${latest.id}/result` : `/student/assessments/${a.id}`;
  const action = showResult ? "View result" : a.state === "in_progress" ? "Resume" : a.state === "available" ? (a.attemptsUsed > 0 ? "Retake" : "Start") : "Open";
  return (
    <li className="flex flex-col gap-3 rounded-lg border border-border bg-card p-4 shadow-sm sm:flex-row sm:items-center">
      <div className="min-w-0 flex-1 space-y-1">
        <div className="flex flex-wrap items-center gap-2">
          <Link to={`/student/assessments/${a.id}`} className="text-sm font-semibold hover:underline">{a.title}</Link>
          <Badge variant={badge.variant}>{badge.label}</Badge>
          <Badge variant="outline">{TYPE_LABEL[a.atype] ?? a.atype}</Badge>
        </div>
        <p className="text-xs text-muted-foreground">
          {a.courseTitle ? `${a.courseCode} · ${a.courseTitle} · ` : ""}
          {a.durationMinutes ? `${a.durationMinutes} min · ` : ""}
          Attempts {a.attemptsUsed}/{a.maxAttempts} · {when(a)}
        </p>
        {latest && (
          <p className="text-xs">
            Latest: {latest.score ?? "—"} / {latest.totalMarks}
            {latest.percent != null && ` (${latest.percent}%)`}
            {latest.pendingManual > 0 && " · some answers await grading"}
            {latest.passed != null && <span className={cn("ml-2 font-medium", latest.passed ? "text-success-text" : "text-danger-text")}>{latest.passed ? "Passed" : "Not passed"}</span>}
          </p>
        )}
      </div>
      <Button asChild size="sm" variant={a.state === "available" || a.state === "in_progress" ? "default" : "outline"}>
        <Link to={to}>{action} <ArrowRight className="size-4" aria-hidden /></Link>
      </Button>
    </li>
  );
}

export function StudentAssessmentsPage() {
  const [tab, setTab] = React.useState<Tab>("overview");
  const q = useQuery({
    queryKey: ["/learn/assessments"],
    queryFn: async () => (await api.get<LearnAssessment[]>("/learn/assessments")).data,
  });
  const all = q.data ?? [];
  const current = TABS.find((t) => t.id === tab)!;
  const items = all.filter(current.match);
  const count = (t: (typeof TABS)[number]) => all.filter(t.match).length;

  return (
    <div className="space-y-5">
      <PageHeader title="Assessments" description="Quizzes, tests and examinations assigned to you." />
      <div role="tablist" aria-label="Assessment sections" className="flex flex-wrap gap-2">
        {TABS.map((t) => (
          <button
            key={t.id} type="button" role="tab" aria-selected={tab === t.id} onClick={() => setTab(t.id)}
            className={cn(
              "inline-flex items-center gap-2 rounded-lg border px-3 py-2 text-sm font-medium focus-visible:outline-2 focus-visible:outline-ring",
              tab === t.id ? "border-primary bg-accent text-accent-foreground" : "border-border bg-card text-muted-foreground hover:bg-secondary/40",
            )}
          >
            <t.icon className="size-4" aria-hidden /> {t.label}
            <span className="rounded-full bg-background px-1.5 text-xs tabular-nums text-foreground">{count(t)}</span>
          </button>
        ))}
      </div>
      {q.isLoading ? (
        <div className="space-y-3"><Skeleton className="h-20 w-full" /><Skeleton className="h-20 w-full" /></div>
      ) : q.isError ? (
        <ErrorState error={q.error} onRetry={() => void q.refetch()} />
      ) : items.length === 0 ? (
        <EmptyState title={current.empty} />
      ) : (
        <ul className="space-y-3">{items.map((a) => <Row key={`${tab}-${a.id}`} a={a} tab={tab} />)}</ul>
      )}
    </div>
  );
}
