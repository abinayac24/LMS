import { CalendarDays } from "lucide-react";
import { PageHeader } from "@/components/app/Common";
import { CourseworkCalendar, type CalendarEvent } from "@/features/lms/coursework/CourseworkCalendar";
import { api } from "@/lib/api";
import { P } from "@/lib/permissions";
import { useAuth } from "@/stores/authStore";

const ymd = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;

interface InstitutionEvent { id: string; title: string; startDate: string; eventType?: string }

/** Student calendar: my assignment dates and results (API) plus the institution's own events. */
export function StudentCalendarPage() {
  return (
    <div className="space-y-4">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-semibold tracking-tight">
          <CalendarDays className="size-6 text-primary" aria-hidden /> Calendar
        </h1>
        <p className="text-sm text-muted-foreground">Assignment and assessment dates, deadlines, closures and results, plus institution events.</p>
      </div>
      <CourseworkCalendar
        queryKey="/learn/calendar"
        endpoint="/learn/calendar"
        assessmentEndpoint="/learn/assessment-calendar"
        hrefFor={(e) => (e.assessmentId ? (e.attemptId ? `/student/assessments/attempt/${e.attemptId}/result` : `/student/assessments/${e.assessmentId}`) : e.assignmentId ? `/student/assignments/${e.assignmentId}` : null)}
        extra={(from, to) => ({
          queryKey: ["/calendar-events", "range", ymd(from), ymd(to)],
          fetch: async () => {
            const rows = (await api.get<InstitutionEvent[]>("/calendar-events", { from: ymd(from), pageSize: 100, sort: "startDate" })).data;
            return rows
              .filter((r) => r.startDate >= ymd(from) && r.startDate < ymd(to))
              .map((r): CalendarEvent => ({ id: `event:${r.id}`, kind: "event", at: new Date(`${r.startDate}T00:00:00`).toISOString(), title: r.title }));
          },
        })}
      />
    </div>
  );
}

/** Staff calendar: assignments of the courses this user may see. No student-level data. */
export function StaffCalendarPage() {
  const can = useAuth((s) => s.session?.permissions ?? []);
  const manage = can.includes(P.COURSE_CONTENT_MANAGE);
  return (
    <div className="space-y-4">
      <PageHeader title="Coursework calendar" description="Scheduled and published assignments, deadlines (including extensions) and closures for your courses." />
      <CourseworkCalendar
        queryKey="/coursework/calendar"
        endpoint="/coursework/calendar"
        assessmentEndpoint={can.includes(P.ASSESSMENT_READ) ? "/assessment-calendar" : undefined}
        hrefFor={(e) => {
          if (e.assessmentId) return e.courseId ? `/app/lms/courses/${e.courseId}/assessments/${e.assessmentId}` : `/app/lms/assessments/${e.assessmentId}`;
          if (!e.courseId) return null;
          const base = `/app/lms/courses/${e.courseId}/assignments`;
          return manage && e.assignmentId && (e.kind === "deadline" || e.kind === "closed") ? `${base}/${e.assignmentId}/submissions` : base;
        }}
      />
    </div>
  );
}
