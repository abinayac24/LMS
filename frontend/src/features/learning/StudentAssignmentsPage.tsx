import { useQuery } from "@tanstack/react-query";
import { ArrowRight, CalendarDays, CheckCircle2, ClipboardCheck, Clock, Hourglass, ListChecks, Search, Send } from "lucide-react";
import * as React from "react";
import { Link } from "react-router-dom";
import { EmptyState, ErrorState } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/form-controls";
import { Skeleton } from "@/components/ui/skeleton";
import { fmtDateTime, SubmissionBadge, timeLeft, type SubmissionStatus } from "@/features/lms/coursework/courseworkShared";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";

export interface LearnAssignmentItem {
  id: string;
  courseId: string;
  courseTitle: string;
  title: string;
  dueAt?: string | null;
  maxMarks: number;
  status: SubmissionStatus;
  lifecycle: "published" | "closed";
  isLate: boolean;
  marks?: number | null;
  attempts: number;
  lastSubmittedAt?: string | null;
}

type Tab = "all" | "upcoming" | "pending" | "submitted" | "overdue" | "evaluated";

const isSubmitted = (a: LearnAssignmentItem) => a.status === "submitted" || a.status === "under_review";

const TABS: { id: Tab; label: string; empty: string; match: (a: LearnAssignmentItem) => boolean }[] = [
  { id: "all", label: "All", empty: "You have no assignments yet.", match: () => true },
  { id: "upcoming", label: "Upcoming", empty: "Nothing is waiting to be started.", match: (a) => a.status === "not_started" },
  { id: "pending", label: "Pending", empty: "You have no pending work. Well done.", match: (a) => a.status === "not_started" || a.status === "overdue" },
  { id: "submitted", label: "Submitted", empty: "No submissions are waiting for evaluation.", match: isSubmitted },
  { id: "overdue", label: "Overdue", empty: "Nothing is overdue.", match: (a) => a.status === "overdue" || a.status === "closed" },
  { id: "evaluated", label: "Evaluated", empty: "No results have been returned yet.", match: (a) => a.status === "evaluated" },
];

const DAY = 86_400_000;
/** Deadline pressure: calm styling that still separates overdue and approaching work. */
function urgency(a: LearnAssignmentItem): "overdue" | "soon" | null {
  if (a.status === "overdue") return "overdue";
  if (a.status === "not_started" && a.dueAt) {
    const left = new Date(a.dueAt).getTime() - Date.now();
    if (left > 0 && left < 2 * DAY) return "soon";
  }
  return null;
}

function actionLabel(a: LearnAssignmentItem): string {
  if (a.status === "evaluated") return "View result";
  if (isSubmitted(a)) return "View submission";
  if (a.status === "not_started") return "Start";
  return "Open";
}

function Remaining({ a }: { a: LearnAssignmentItem }) {
  if (a.status === "evaluated" || isSubmitted(a)) return null;
  if (a.status === "closed") return <span className="text-xs text-muted-foreground">Submissions closed</span>;
  const t = timeLeft(a.dueAt);
  if (!t) return <span className="text-xs text-muted-foreground">No deadline</span>;
  const u = urgency(a);
  return (
    <span className={cn("inline-flex items-center gap-1 text-xs font-medium", u === "overdue" ? "text-danger-text" : u === "soon" ? "text-warning-text" : "text-muted-foreground")}>
      <Clock className="size-3" aria-hidden /> {t.text}
    </span>
  );
}

function Summary({
  icon: Icon, label, value, active, onClick,
}: { icon: typeof ClipboardCheck; label: string; value: number; active: boolean; onClick: () => void }) {
  return (
    <button
      type="button" onClick={onClick} aria-pressed={active}
      className={cn(
        "flex items-center gap-3 rounded-lg border bg-card px-3.5 py-3 text-left shadow-sm transition-colors hover:bg-secondary/40 focus-visible:outline-2 focus-visible:outline-ring",
        active ? "border-primary ring-1 ring-primary/30" : "border-border",
      )}
    >
      <span className={cn("flex size-9 shrink-0 items-center justify-center rounded-md", active ? "bg-primary text-primary-foreground" : "bg-accent text-accent-foreground")}>
        <Icon className="size-[1.125rem]" aria-hidden />
      </span>
      <span className="min-w-0">
        <span className="block text-xl font-semibold leading-tight tabular-nums">{value}</span>
        <span className="block truncate text-xs text-muted-foreground">{label}</span>
      </span>
    </button>
  );
}

const GRID = "md:grid-cols-[minmax(0,2.4fr)_minmax(0,1.4fr)_5rem_8.5rem_minmax(0,1.2fr)_7.5rem]";

export function StudentAssignmentsPage() {
  const q = useQuery({
    queryKey: ["/learn/coursework"],
    queryFn: async () => (await api.get<LearnAssignmentItem[]>("/learn/coursework")).data,
  });
  const [tab, setTab] = React.useState<Tab>("all");
  const [search, setSearch] = React.useState("");
  const list = q.data ?? [];
  const current = TABS.find((t) => t.id === tab)!;
  const needle = search.trim().toLowerCase();
  const rows = list.filter(current.match).filter((a) => !needle || a.title.toLowerCase().includes(needle) || a.courseTitle.toLowerCase().includes(needle));
  const count = (id: Tab) => list.filter(TABS.find((t) => t.id === id)!.match).length;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="space-y-1">
          <h1 className="text-2xl font-semibold tracking-tight">Assignments</h1>
          <p className="max-w-2xl text-sm text-muted-foreground">Coursework set for your courses, with deadlines, submission status and results.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button asChild variant="outline" size="sm"><Link to="/student/calendar"><CalendarDays /> Calendar</Link></Button>
          <Button asChild variant="outline" size="sm"><Link to="/student/learning"><ListChecks /> My Learning</Link></Button>
        </div>
      </div>

      {q.isError ? (
        <ErrorState error={q.error} onRetry={() => q.refetch()} />
      ) : q.isLoading ? (
        <div className="space-y-3" aria-busy>
          <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-5">{Array.from({ length: 5 }).map((_, i) => <Skeleton key={i} className="h-[4.25rem]" />)}</div>
          <Skeleton className="h-10 w-full" />
          {[0, 1, 2, 3].map((i) => <Skeleton key={i} className="h-16 w-full" />)}
        </div>
      ) : list.length === 0 ? (
        <EmptyState title="No assignments yet" description="Assignments appear here once your faculty publishes them for a course you are enrolled in." />
      ) : (
        <>
          <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-5">
            <Summary icon={ClipboardCheck} label="Total assignments" value={list.length} active={tab === "all"} onClick={() => setTab("all")} />
            <Summary icon={CalendarDays} label="Upcoming" value={count("upcoming")} active={tab === "upcoming"} onClick={() => setTab("upcoming")} />
            <Summary icon={Hourglass} label="Pending" value={count("pending")} active={tab === "pending"} onClick={() => setTab("pending")} />
            <Summary icon={Send} label="Submitted" value={count("submitted")} active={tab === "submitted"} onClick={() => setTab("submitted")} />
            <Summary icon={CheckCircle2} label="Evaluated" value={count("evaluated")} active={tab === "evaluated"} onClick={() => setTab("evaluated")} />
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3">
            <div role="tablist" aria-label="Filter assignments" className="inline-flex max-w-full gap-0.5 overflow-x-auto rounded-lg border border-border bg-muted/50 p-0.5 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden">
              {TABS.map((t) => {
                const active = t.id === tab;
                return (
                  <button
                    key={t.id} role="tab" type="button" aria-selected={active} onClick={() => setTab(t.id)}
                    className={cn(
                      "flex shrink-0 items-center gap-1.5 rounded-md px-3 py-1.5 text-sm font-medium transition-colors",
                      active ? "bg-card text-foreground shadow-sm" : "text-muted-foreground hover:text-foreground",
                    )}
                  >
                    {t.label}
                    <span className={cn("rounded-full px-1.5 text-xs tabular-nums", active ? "bg-accent text-accent-foreground" : "bg-muted")}>{count(t.id)}</span>
                  </button>
                );
              })}
            </div>
            <div className="relative w-full sm:w-64">
              <Search className="pointer-events-none absolute left-2.5 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" aria-hidden />
              <Input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search title or course" aria-label="Search assignments" className="pl-8" />
            </div>
          </div>

          {rows.length === 0 ? (
            <EmptyState
              title={needle ? "No matching assignments" : `Nothing in “${current.label}”`}
              description={needle ? "Try a different title or course name." : current.empty}
              action={(needle || tab !== "all") && <Button variant="outline" size="sm" onClick={() => { setSearch(""); setTab("all"); }}>Show all assignments</Button>}
            />
          ) : (
            <div className="overflow-hidden rounded-lg border border-border bg-card shadow-sm">
              <div className={cn("hidden gap-4 border-b border-border bg-muted/40 px-4 py-2 text-xs font-semibold uppercase tracking-wide text-muted-foreground md:grid", GRID)}>
                <span>Assignment</span><span>Deadline</span><span className="text-right">Marks</span><span>Status</span><span>Last submission</span><span className="text-right">Action</span>
              </div>
              <ul className="divide-y divide-border">
                {rows.map((a) => {
                  const u = urgency(a);
                  return (
                    <li key={a.id} className={cn("border-l-[3px]", u === "overdue" ? "border-l-danger/70" : u === "soon" ? "border-l-warning" : "border-l-transparent")}>
                      <Link to={`/student/assignments/${a.id}`} className={cn("grid items-center gap-x-4 gap-y-1.5 px-4 py-3 transition-colors hover:bg-secondary/40 focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-ring", GRID)}>
                        <span className="min-w-0">
                          <span className="block truncate text-sm font-semibold">{a.title}</span>
                          <span className="block truncate text-xs text-muted-foreground">{a.courseTitle}</span>
                        </span>
                        <span className="text-sm">
                          <span className="block text-sm">{a.dueAt ? fmtDateTime(a.dueAt) : "No deadline"}</span>
                          <Remaining a={a} />
                        </span>
                        <span className="text-sm tabular-nums md:text-right">
                          {a.status === "evaluated" && a.marks != null ? <strong className="font-semibold">{a.marks}</strong> : <span className="text-muted-foreground md:hidden">Marks: </span>}
                          <span className="text-xs text-muted-foreground">{a.status === "evaluated" && a.marks != null ? " / " : ""}{a.maxMarks}{a.status === "evaluated" && a.marks != null ? "" : " max"}</span>
                        </span>
                        <span className="flex flex-wrap items-center gap-1.5">
                          <SubmissionBadge status={a.status} />
                          {a.isLate && <Badge variant="warning">Late</Badge>}
                        </span>
                        <span className="text-sm text-muted-foreground">
                          {a.lastSubmittedAt ? (
                            <>
                              <span className="block">{fmtDateTime(a.lastSubmittedAt)}</span>
                              {a.attempts > 1 && <span className="block text-xs">Attempt {a.attempts}</span>}
                            </>
                          ) : "No submission yet"}
                        </span>
                        <span className="md:text-right">
                          <span className="inline-flex items-center gap-1 rounded-md border border-border bg-card px-2.5 py-1 text-xs font-medium text-primary">
                            {actionLabel(a)} <ArrowRight className="size-3" aria-hidden />
                          </span>
                        </span>
                      </Link>
                    </li>
                  );
                })}
              </ul>
            </div>
          )}
        </>
      )}
    </div>
  );
}
