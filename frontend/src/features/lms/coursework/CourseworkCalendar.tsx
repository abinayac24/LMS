import { useQuery } from "@tanstack/react-query";
import { ChevronLeft, ChevronRight } from "lucide-react";
import * as React from "react";
import { Link } from "react-router-dom";
import { ErrorState } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { SubmissionBadge, type SubmissionStatus } from "@/features/lms/coursework/courseworkShared";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";

/** One dated item. `status` is the learner's state (student calendar) or the lifecycle (staff calendar). */
export interface CalendarEvent {
  id: string;
  kind: "published" | "scheduled" | "deadline" | "closed" | "submitted" | "evaluated" | "event" | "assessment_opens" | "assessment_closes" | "assessment_result";
  assessmentId?: string;
  attemptId?: string;
  at: string;
  title: string;
  courseId?: string;
  courseTitle?: string;
  assignmentId?: string;
  status?: string;
  extended?: boolean;
  originalDueAt?: string | null;
  marks?: number | null;
  maxMarks?: number | null;
}

type View = "month" | "week" | "agenda";

const KIND: Record<CalendarEvent["kind"], { label: string; dot: string; chip: string }> = {
  published: { label: "Published", dot: "bg-success", chip: "bg-success-subtle text-success-text" },
  scheduled: { label: "Scheduled", dot: "bg-info", chip: "bg-info-subtle text-info-text" },
  deadline: { label: "Deadline", dot: "bg-danger", chip: "bg-danger-subtle text-danger-text" },
  closed: { label: "Closed", dot: "bg-muted-foreground", chip: "bg-muted text-muted-foreground" },
  submitted: { label: "Submitted", dot: "bg-primary", chip: "bg-accent text-accent-foreground" },
  evaluated: { label: "Result returned", dot: "bg-success", chip: "bg-success-subtle text-success-text" },
  event: { label: "Institution", dot: "bg-warning", chip: "bg-warning-subtle text-warning-text" },
  assessment_opens: { label: "Assessment opens", dot: "bg-info", chip: "bg-info-subtle text-info-text" },
  assessment_closes: { label: "Assessment closes", dot: "bg-danger", chip: "bg-danger-subtle text-danger-text" },
  assessment_result: { label: "Assessment result", dot: "bg-success", chip: "bg-success-subtle text-success-text" },
};

const startOfDay = (d: Date) => new Date(d.getFullYear(), d.getMonth(), d.getDate());
const addDays = (d: Date, n: number) => { const x = new Date(d); x.setDate(x.getDate() + n); return x; };
const key = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const mondayOf = (d: Date) => addDays(startOfDay(d), -((d.getDay() + 6) % 7));
const sameDay = (a: Date, b: Date) => key(a) === key(b);
const time = (iso: string) => new Date(iso).toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" });
const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

function range(view: View, cursor: Date): { from: Date; to: Date } {
  if (view === "week") { const from = mondayOf(cursor); return { from, to: addDays(from, 7) }; }
  if (view === "agenda") { const from = new Date(cursor.getFullYear(), cursor.getMonth(), 1); return { from, to: new Date(cursor.getFullYear(), cursor.getMonth() + 1, 1) }; }
  const from = mondayOf(new Date(cursor.getFullYear(), cursor.getMonth(), 1));
  return { from, to: addDays(from, 42) };
}

function title(view: View, cursor: Date, from: Date): string {
  if (view === "week") {
    const end = addDays(from, 6);
    return `${from.toLocaleDateString(undefined, { day: "numeric", month: "short" })} – ${end.toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" })}`;
  }
  return cursor.toLocaleDateString(undefined, { month: "long", year: "numeric" });
}

function step(view: View, cursor: Date, dir: 1 | -1): Date {
  if (view === "week") return addDays(cursor, 7 * dir);
  return new Date(cursor.getFullYear(), cursor.getMonth() + dir, 1);
}

function Chip({ e, href, compact }: { e: CalendarEvent; href: string | null; compact?: boolean }) {
  const k = KIND[e.kind];
  const label = e.kind === "deadline" && e.extended ? "Deadline (extended)" : k.label;
  const body = (
    <span className={cn("flex w-full items-center gap-1.5 rounded px-1.5 py-0.5 text-left text-xs", k.chip)} title={`${label}: ${e.title}${e.courseTitle ? ` · ${e.courseTitle}` : ""}`}>
      <span aria-hidden className={cn("size-1.5 shrink-0 rounded-full", k.dot)} />
      <span className="truncate">{compact ? e.title : `${time(e.at)} ${e.title}`}</span>
    </span>
  );
  return href ? <Link to={href} className="block rounded focus-visible:outline-2 focus-visible:outline-ring">{body}</Link> : body;
}

function Row({ e, href }: { e: CalendarEvent; href: string | null }) {
  const k = KIND[e.kind];
  const inner = (
    <>
      <span aria-hidden className={cn("mt-1.5 size-2 shrink-0 rounded-full", k.dot)} />
      <span className="w-14 shrink-0 text-xs tabular-nums text-muted-foreground">{e.kind === "event" ? "" : time(e.at)}</span>
      <span className="min-w-0 flex-1">
        <span className="block truncate text-sm font-medium">{e.title}</span>
        <span className="block truncate text-xs text-muted-foreground">
          {k.label}{e.kind === "deadline" && e.extended ? " · extended" : ""}{e.courseTitle ? ` · ${e.courseTitle}` : ""}
          {(e.kind === "evaluated" || e.kind === "assessment_result") && e.marks != null && e.maxMarks != null ? ` · ${e.marks}/${e.maxMarks}` : ""}
        </span>
      </span>
      {e.kind === "deadline" && e.status && (
        ["not_started", "overdue", "closed", "submitted", "under_review", "evaluated"].includes(e.status)
          ? <SubmissionBadge status={e.status as SubmissionStatus} />
          : <Badge className="capitalize">{e.status}</Badge>
      )}
    </>
  );
  const cls = "flex items-start gap-3 px-3 py-2";
  return href ? <Link to={href} className={cn(cls, "transition-colors hover:bg-secondary/40")}>{inner}</Link> : <div className={cls}>{inner}</div>;
}

/**
 * Month / week / agenda calendar over `endpoint` (`/learn/calendar` or `/coursework/calendar`).
 * Events come from the API only; `extra` lets the caller merge other real sources (institution events).
 */
export function CourseworkCalendar({
  queryKey, endpoint, hrefFor, extra, assessmentEndpoint,
}: {
  queryKey: string;
  endpoint: string;
  hrefFor: (e: CalendarEvent) => string | null;
  extra?: (from: Date, to: Date) => { queryKey: unknown[]; fetch: () => Promise<CalendarEvent[]> };
  assessmentEndpoint?: string;
}) {
  const [view, setView] = React.useState<View>("month");
  const [cursor, setCursor] = React.useState(() => startOfDay(new Date()));
  const [day, setDay] = React.useState<Date | null>(null);
  const [hidden, setHidden] = React.useState<Set<string>>(new Set());
  const { from, to } = range(view, cursor);

  const main = useQuery({
    queryKey: [queryKey, from.toISOString(), to.toISOString()],
    queryFn: async () => (await api.get<CalendarEvent[]>(endpoint, { from: from.toISOString(), to: to.toISOString() })).data,
  });
  const ex = extra?.(from, to);
  const side = useQuery({
    queryKey: ex?.queryKey ?? ["calendar-extra-off"],
    enabled: !!ex,
    queryFn: ex?.fetch ?? (async () => []),
  });
  const assess = useQuery({
    queryKey: ["assessment-calendar", assessmentEndpoint, from.toISOString(), to.toISOString()],
    enabled: !!assessmentEndpoint,
    queryFn: async () => (await api.get<CalendarEvent[]>(assessmentEndpoint ?? "", { from: from.toISOString(), to: to.toISOString() })).data,
  });

  const events = React.useMemo(
    () => [...(main.data ?? []), ...(side.data ?? []), ...(assess.data ?? [])].filter((e) => !hidden.has(e.kind)).sort((a, b) => a.at.localeCompare(b.at)),
    [main.data, side.data, assess.data, hidden],
  );
  const byDay = React.useMemo(() => {
    const m = new Map<string, CalendarEvent[]>();
    for (const e of events) { const k = key(new Date(e.at)); m.set(k, [...(m.get(k) ?? []), e]); }
    return m;
  }, [events]);
  const kinds = (Object.keys(KIND) as CalendarEvent["kind"][]).filter((k) => extra || k !== "event");
  const today = startOfDay(new Date());
  const days = Array.from({ length: view === "week" ? 7 : 42 }, (_, i) => addDays(from, i));
  const selected = day ? byDay.get(key(day)) ?? [] : [];

  const go = (dir: 1 | -1) => { setCursor(step(view, cursor, dir)); setDay(null); };

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-1.5">
          <Button variant="outline" size="icon" aria-label="Previous" onClick={() => go(-1)}><ChevronLeft /></Button>
          <Button variant="outline" size="icon" aria-label="Next" onClick={() => go(1)}><ChevronRight /></Button>
          <Button variant="outline" size="sm" onClick={() => { setCursor(today); setDay(null); }}>Today</Button>
          <h2 className="ml-2 text-base font-semibold" aria-live="polite">{title(view, cursor, from)}</h2>
        </div>
        <div role="tablist" aria-label="Calendar view" className="inline-flex rounded-md border border-border bg-card p-0.5">
          {(["month", "week", "agenda"] as View[]).map((v) => (
            <button
              key={v} role="tab" type="button" aria-selected={view === v} onClick={() => { setView(v); setDay(null); }}
              className={cn("rounded px-3 py-1 text-sm font-medium capitalize", view === v ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:text-foreground")}
            >{v}</button>
          ))}
        </div>
      </div>

      <div className="flex flex-wrap gap-1.5" role="group" aria-label="Show event types">
        {kinds.map((k) => {
          const off = hidden.has(k);
          return (
            <button
              key={k} type="button" aria-pressed={!off}
              onClick={() => setHidden((s) => { const n = new Set(s); if (n.has(k)) n.delete(k); else n.add(k); return n; })}
              className={cn("flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium", off ? "border-border text-muted-foreground line-through" : "border-border bg-card")}
            >
              <span aria-hidden className={cn("size-2 rounded-full", KIND[k].dot, off && "opacity-30")} />{KIND[k].label}
            </button>
          );
        })}
      </div>

      {main.isError ? (
        <ErrorState error={main.error} onRetry={() => main.refetch()} />
      ) : main.isLoading ? (
        <Skeleton className="h-96 w-full" />
      ) : view === "agenda" ? (
        events.length === 0 ? (
          <p className="rounded-lg border border-dashed border-border bg-card px-4 py-10 text-center text-sm text-muted-foreground">Nothing scheduled this month.</p>
        ) : (
          <div className="divide-y divide-border overflow-hidden rounded-lg border border-border bg-card">
            {Array.from(byDay.entries()).map(([k, list]) => {
              const d = new Date(list[0].at);
              return (
                <section key={k} aria-label={d.toDateString()}>
                  <h3 className={cn("bg-muted/40 px-3 py-1.5 text-xs font-semibold uppercase tracking-wide text-muted-foreground", sameDay(d, today) && "text-primary")}>
                    {d.toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "long" })}{sameDay(d, today) && " · Today"}
                  </h3>
                  <div className="divide-y divide-border">{list.map((e) => <Row key={e.id} e={e} href={hrefFor(e)} />)}</div>
                </section>
              );
            })}
          </div>
        )
      ) : (
        <div className="overflow-hidden rounded-lg border border-border bg-card">
          <div className="grid grid-cols-7 border-b border-border bg-muted/40 text-center text-xs font-medium uppercase tracking-wide text-muted-foreground">
            {WEEKDAYS.map((w) => <div key={w} className="py-1.5">{w}</div>)}
          </div>
          <div className="grid grid-cols-7">
            {days.map((d) => {
              const list = byDay.get(key(d)) ?? [];
              const outside = view === "month" && d.getMonth() !== cursor.getMonth();
              const limit = view === "week" ? 12 : 3;
              return (
                <div
                  key={key(d)}
                  className={cn("min-h-24 border-b border-r border-border p-1 [&:nth-child(7n)]:border-r-0", view === "week" && "min-h-64", outside && "bg-muted/30", day && sameDay(day, d) && "bg-accent/40")}
                >
                  <button
                    type="button" onClick={() => setDay(sameDay(d, day ?? new Date(0)) ? null : d)} aria-label={d.toDateString()}
                    className={cn("mb-1 flex size-6 items-center justify-center rounded-full text-xs tabular-nums", sameDay(d, today) ? "bg-primary font-semibold text-primary-foreground" : outside ? "text-muted-foreground" : "hover:bg-secondary")}
                  >{d.getDate()}</button>
                  <div className="space-y-0.5">
                    {list.slice(0, limit).map((e) => <Chip key={e.id} e={e} href={hrefFor(e)} compact={view === "month"} />)}
                    {list.length > limit && (
                      <button type="button" onClick={() => setDay(d)} className="px-1.5 text-xs text-muted-foreground hover:text-foreground">+{list.length - limit} more</button>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {day && view !== "agenda" && (
        <section aria-label="Selected day" className="overflow-hidden rounded-lg border border-border bg-card">
          <div className="flex items-center justify-between bg-muted/40 px-3 py-1.5">
            <h3 className="text-sm font-semibold">{day.toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "long", year: "numeric" })}</h3>
            <Button variant="ghost" size="sm" onClick={() => setDay(null)}>Clear</Button>
          </div>
          {selected.length === 0 ? <p className="px-3 py-4 text-sm text-muted-foreground">Nothing on this day.</p> : (
            <div className="divide-y divide-border">{selected.map((e) => <Row key={e.id} e={e} href={hrefFor(e)} />)}</div>
          )}
        </section>
      )}
    </div>
  );
}
