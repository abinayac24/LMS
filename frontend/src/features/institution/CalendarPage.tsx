import { useQuery } from "@tanstack/react-query";
import { ChevronLeft, ChevronRight } from "lucide-react";
import * as React from "react";
import { PageHeader, StatusBadge } from "@/components/app/Common";
import { ErrorState } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { ResourcePage, type ResourceConfig, type Row } from "@/features/resource/ResourcePage";
import { api } from "@/lib/api";
import { P } from "@/lib/permissions";
import { useAuth } from "@/stores/authStore";
import { cn, formatDate } from "@/lib/utils";

const EVENT_TYPES = [
  { value: "holiday", label: "Holiday" },
  { value: "exam", label: "Exam" },
  { value: "event", label: "Event" },
  { value: "deadline", label: "Deadline" },
  { value: "registration", label: "Registration" },
  { value: "orientation", label: "Orientation" },
  { value: "break", label: "Break" },
  { value: "meeting", label: "Meeting" },
  { value: "training", label: "Training" },
  { value: "other", label: "Other" },
];

const AUDIENCES = [
  { value: "all", label: "Everyone" },
  { value: "staff", label: "Staff only" },
  { value: "students", label: "Students and staff" },
];

const typeLabel = (value: string) => EVENT_TYPES.find((t) => t.value === value)?.label ?? value;
const audienceLabel = (value: string) => AUDIENCES.find((a) => a.value === value)?.label ?? value;
const hhmm = (t?: string | null) => (t ? t.slice(0, 5) : "");
const timeRange = (r: Row) => (r.isAllDay ? "All day" : `${hhmm(r.startTime)} – ${hhmm(r.endTime)}`);

const code = (r: any) => `${r.name} (${r.code})`;

const listConfig: ResourceConfig = {
  readPermission: P.CALENDAR_READ, managePermission: P.CALENDAR_MANAGE,
  title: "Academic calendar", singular: "event", endpoint: "/calendar-events", deletable: true, defaultSort: "startDate", statusActions: true,
  description: "Holidays, exams, deadlines and events across the institution.",
  wideForm: true, historyEntity: "calendar_event", exportable: true,
  filters: [
    { name: "eventType", label: "Type", options: EVENT_TYPES },
    { name: "visibility", label: "Audience", options: AUDIENCES },
  ],
  columns: [
    { id: "title", header: "Event", sortKey: "title", cell: (r) => <span className="font-medium">{r.title}</span> },
    { id: "type", header: "Type", sortKey: "eventType", cell: (r) => typeLabel(r.eventType) },
    { id: "start", header: "From", sortKey: "startDate", cell: (r) => formatDate(r.startDate) },
    { id: "end", header: "To", cell: (r) => formatDate(r.endDate) },
    { id: "time", header: "Time", cell: (r) => <span title={r.timezone ?? undefined}>{timeRange(r)}</span> },
    { id: "audience", header: "Audience", sortKey: "visibility", cell: (r) => audienceLabel(r.visibility) },
    { id: "scope", header: "Applies to", cell: (r) => r.departmentName ?? r.campusName ?? "Whole institution" },
    { id: "status", header: "Status", cell: (r) => <StatusBadge status={r.status} /> },
  ],
  fields: [
    { name: "title", label: "Title", required: true, maxLength: 160 },
    { name: "eventType", label: "Type", type: "select", required: true, options: EVENT_TYPES },
    { name: "startDate", label: "Start date", type: "date", required: true },
    { name: "endDate", label: "End date", type: "date", required: true, hint: "Same as the start date for a one-day event." },
    { name: "startTime", label: "Start time (optional)", type: "time", hint: "Leave both times empty for an all-day event." },
    { name: "endTime", label: "End time (optional)", type: "time" },
    {
      name: "timezone", label: "Timezone", maxLength: 64, placeholder: "Asia/Kolkata",
      hint: "IANA name. Empty = the institution's timezone.",
      visibleWhen: (v) => !!v.startTime || !!v.endTime,
    },
    { name: "visibility", label: "Audience", type: "select", required: true, options: AUDIENCES },
    { name: "campusId", label: "Campus (optional)", type: "select", createOnly: true, optionsFrom: { endpoint: "/campuses", label: code } },
    { name: "departmentId", label: "Department (optional)", type: "select", createOnly: true, optionsFrom: { endpoint: "/departments", label: code } },
    { name: "description", label: "Description", type: "textarea", maxLength: 2000 },
  ],
};

const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const iso = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const VARIANT: Record<string, "danger" | "warning" | "info" | "primary" | "neutral"> = {
  holiday: "danger", exam: "warning", deadline: "warning", event: "primary", meeting: "info",
};

/** Monday-first grid of the weeks that cover `month` (a date inside the month). */
function weeksOf(month: Date): Date[][] {
  const first = new Date(month.getFullYear(), month.getMonth(), 1);
  const start = new Date(first);
  start.setDate(first.getDate() - ((first.getDay() + 6) % 7));
  const last = new Date(month.getFullYear(), month.getMonth() + 1, 0);
  const weeks: Date[][] = [];
  for (const cursor = new Date(start); cursor <= last; ) {
    const week: Date[] = [];
    for (let i = 0; i < 7; i++) {
      week.push(new Date(cursor));
      cursor.setDate(cursor.getDate() + 1);
    }
    weeks.push(week);
  }
  return weeks;
}

function MonthView() {
  const [month, setMonth] = React.useState(() => new Date());
  const weeks = React.useMemo(() => weeksOf(month), [month]);
  const from = iso(weeks[0][0]);
  const to = iso(weeks[weeks.length - 1][6]);
  const events = useQuery({
    queryKey: ["/calendar-events", "month", from, to],
    queryFn: async () => (await api.get<Row[]>("/calendar-events", { from, to, status: "active", pageSize: 200, sort: "startDate" })).data,
  });
  const eventsOn = (day: string) => (events.data ?? []).filter((e) => e.startDate <= day && e.endDate >= day);
  const today = iso(new Date());
  const monthName = month.toLocaleDateString(undefined, { month: "long", year: "numeric" });
  // Events shown in the grid may belong to the neighbouring months; "empty" is about this month.
  const monthStart = iso(new Date(month.getFullYear(), month.getMonth(), 1));
  const monthEnd = iso(new Date(month.getFullYear(), month.getMonth() + 1, 0));
  const emptyMonth = !events.isLoading && !events.error && !(events.data ?? []).some((e) => e.startDate <= monthEnd && e.endDate >= monthStart);

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between gap-2">
        <h2 className="text-base font-semibold">{monthName}</h2>
        <div className="flex items-center gap-1">
          <Button variant="outline" size="icon" aria-label="Previous month" onClick={() => setMonth((m) => new Date(m.getFullYear(), m.getMonth() - 1, 1))}>
            <ChevronLeft />
          </Button>
          <Button variant="outline" onClick={() => setMonth(new Date())}>Today</Button>
          <Button variant="outline" size="icon" aria-label="Next month" onClick={() => setMonth((m) => new Date(m.getFullYear(), m.getMonth() + 1, 1))}>
            <ChevronRight />
          </Button>
        </div>
      </div>
      {events.error ? (
        <ErrorState error={events.error} onRetry={() => events.refetch()} />
      ) : events.isLoading ? (
        <Skeleton className="h-96 w-full" />
      ) : (
        <div className="overflow-x-auto rounded-lg border bg-card">
          {emptyMonth && (
            <p role="status" className="border-b bg-muted/40 px-3 py-2 text-sm text-muted-foreground">
              No events in {monthName}. Use the arrows to look at another month.
            </p>
          )}
          <div className="grid min-w-[44rem] grid-cols-7 border-b bg-muted/40 text-xs font-medium uppercase tracking-wide text-muted-foreground">
            {WEEKDAYS.map((d) => (
              <div key={d} className="px-2 py-2">{d}</div>
            ))}
          </div>
          {weeks.map((week) => (
            <div key={iso(week[0])} className="grid min-w-[44rem] grid-cols-7 border-b last:border-b-0">
              {week.map((day) => {
                const key = iso(day);
                const items = eventsOn(key);
                const outside = day.getMonth() !== month.getMonth();
                return (
                  <div key={key} className={cn("min-h-24 space-y-1 border-r p-1.5 last:border-r-0", outside && "bg-muted/30 text-muted-foreground")}>
                    <div className={cn("text-xs tabular-nums", key === today && "font-semibold text-primary")}>{day.getDate()}</div>
                    {items.slice(0, 3).map((e) => (
                      <Badge
                        key={e.id}
                        variant={VARIANT[e.eventType] ?? "neutral"}
                        className="block max-w-full truncate"
                        title={`${e.title} · ${typeLabel(e.eventType)} · ${timeRange(e)}`}
                      >
                        {!e.isAllDay && <span className="tabular-nums">{hhmm(e.startTime)} </span>}
                        {e.title}
                      </Badge>
                    ))}
                    {items.length > 3 && <div className="text-xs text-muted-foreground">+{items.length - 3} more</div>}
                  </div>
                );
              })}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

/** Academic calendar: the usual list (manage events) or a month grid (read-only overview). */
export function CalendarPage() {
  const [view, setView] = React.useState<"list" | "month">("list");
  // Students only look at the calendar: no actions menu, no create, no status filter.
  const isStudent = useAuth((s) => s.session?.user.userType === "student");
  const toggle = (
    <div className="inline-flex rounded-md border bg-card p-0.5" role="group" aria-label="Calendar view">
      {(["list", "month"] as const).map((v) => (
        <Button key={v} variant={view === v ? "default" : "ghost"} size="sm" aria-pressed={view === v} onClick={() => setView(v)}>
          {v === "list" ? "List" : "Month"}
        </Button>
      ))}
    </div>
  );
  // "Staff only" is meaningless for students (the API never returns such events to them): no
  // Audience filter or column in their portal.
  const config: ResourceConfig = isStudent
    ? {
        ...listConfig,
        headerActions: toggle,
        readOnly: true,
        filters: listConfig.filters?.filter((f) => f.name !== "visibility"),
        columns: listConfig.columns.filter((c) => c.id !== "audience"),
      }
    : { ...listConfig, headerActions: toggle };
  if (view === "list") return <ResourcePage config={config} />;
  return (
    <div className="space-y-5">
      <PageHeader title={listConfig.title} description={listConfig.description} actions={toggle} />
      <MonthView />
    </div>
  );
}
