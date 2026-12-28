import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { Download, Eye } from "lucide-react";
import * as React from "react";
import { NavLink, useParams } from "react-router-dom";
import { toast } from "sonner";
import { DataTable, type DataColumn } from "@/components/app/DataTable";
import { Breadcrumbs, PageHeader, SearchBox } from "@/components/app/Common";
import { ErrorState } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Select } from "@/components/ui/form-controls";
import { Skeleton } from "@/components/ui/skeleton";
import { CurriculumTree } from "@/features/learning/CurriculumTree";
import { ProgressBar, type CourseStatus, type LearnModule } from "@/features/learning/learningShared";
import { api, downloadFile, errorMessage } from "@/lib/api";
import { P } from "@/lib/permissions";
import { cn } from "@/lib/utils";
import { useAuth } from "@/stores/authStore";

interface ProgressCourse { id: string; code: string; title: string; status: string }
interface StudentProgress {
  studentId: string;
  fullName: string;
  enrollmentNo: string;
  batchName: string;
  sectionName?: string | null;
  status: CourseStatus;
  completedLessons: number;
  totalLessons: number;
  progressPercent: number;
  lastLessonId?: string | null;
  lastLessonTitle?: string | null;
  lastAccessedAt?: string | null;
  completedAt?: string | null;
}
interface CourseProgress {
  course: ProgressCourse;
  summary: { enrolled: number; notStarted: number; inProgress: number; completed: number; completionPercent: number };
  students: StudentProgress[];
}
interface StudentDetail {
  course: ProgressCourse;
  student: StudentProgress;
  completedRequired: number;
  pendingRequired: { id: string; title: string }[];
  modules: LearnModule[];
}

const STATUS_LABEL: Record<CourseStatus, string> = { not_started: "Not started", in_progress: "In progress", completed: "Completed" };
const STATUS_VARIANT: Record<CourseStatus, "neutral" | "info" | "success"> = { not_started: "neutral", in_progress: "info", completed: "success" };
const PAGE_SIZE = 20;

const fmt = (iso?: string | null) => (iso ? new Date(iso).toLocaleString() : "—");

/** Content | Progress strip shared by the course builder and the progress page. */
export function CourseTabs({ courseId }: { courseId: string }) {
  const can = useAuth((s) => s.can);
  const tab = ({ isActive }: { isActive: boolean }) =>
    cn(
      "-mb-px border-b-2 px-3 py-2 text-sm font-medium transition-colors",
      isActive ? "border-primary text-foreground" : "border-transparent text-muted-foreground hover:text-foreground",
    );
  return (
    <nav aria-label="Course sections" className="flex gap-1 border-b border-border">
      <NavLink to={`/app/lms/courses/${courseId}/content`} className={tab}>Content</NavLink>
      {can(P.COURSE_VIEW) && <NavLink to={`/app/lms/courses/${courseId}/assignments`} className={tab}>Assignments</NavLink>}
      {can(P.ASSESSMENT_READ) && <NavLink to={`/app/lms/courses/${courseId}/assessments`} className={tab}>Assessments</NavLink>}
      {can(P.COURSE_VIEW) && <NavLink to={`/app/lms/courses/${courseId}/progress`} className={tab}>Progress</NavLink>}
    </nav>
  );
}

function SummaryCard({ label, value, hint }: { label: string; value: number | string; hint?: string }) {
  return (
    <div className="rounded-lg border border-border bg-card p-4 shadow-sm">
      <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">{label}</p>
      <p className="mt-1 text-2xl font-semibold tabular-nums">{value}</p>
      {hint && <p className="text-xs text-muted-foreground">{hint}</p>}
    </div>
  );
}

function StudentDetailDialog({ courseId, studentId, onClose }: { courseId: string; studentId: string | null; onClose: () => void }) {
  const q = useQuery({
    queryKey: ["/courses", courseId, "progress", "students", studentId],
    enabled: !!studentId,
    queryFn: async () => (await api.get<StudentDetail>(`/courses/${courseId}/progress/students/${studentId}`)).data,
  });
  const d = q.data;
  return (
    <Dialog open={!!studentId} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-h-[90vh] max-w-2xl overflow-y-auto">
        <DialogHeader>
          <DialogTitle>{d ? d.student.fullName : "Student progress"}</DialogTitle>
          <DialogDescription>
            {d ? `${d.student.enrollmentNo} · ${d.student.batchName}${d.student.sectionName ? ` / ${d.student.sectionName}` : ""}` : "Loading…"}
          </DialogDescription>
        </DialogHeader>
        {q.isError ? (
          <ErrorState error={q.error} onRetry={() => q.refetch()} />
        ) : !d ? (
          <Skeleton className="h-64 w-full" />
        ) : (
          <div className="space-y-5">
            <section className="space-y-2" aria-label="Overall progress">
              <div className="flex flex-wrap items-center gap-2">
                <Badge variant={STATUS_VARIANT[d.student.status]}>{STATUS_LABEL[d.student.status]}</Badge>
                {d.student.completedAt && <span className="text-xs text-muted-foreground">Completed {fmt(d.student.completedAt)}</span>}
              </div>
              <ProgressBar percent={d.student.progressPercent} label={`${d.student.fullName} progress`} />
              <p className="text-sm text-muted-foreground">
                {d.completedRequired} of {d.student.totalLessons} required lessons complete · {d.student.progressPercent}%
              </p>
              <p className="text-sm">
                <span className="text-muted-foreground">Last accessed: </span>
                {d.student.lastLessonTitle ? `${d.student.lastLessonTitle} · ${fmt(d.student.lastAccessedAt)}` : "Not opened yet"}
              </p>
            </section>
            {d.pendingRequired.length > 0 && (
              <section aria-label="Pending required lessons" className="space-y-1">
                <h3 className="text-sm font-semibold">Pending required lessons ({d.pendingRequired.length})</h3>
                <ul className="list-inside list-disc text-sm text-muted-foreground">
                  {d.pendingRequired.map((l) => <li key={l.id}>{l.title}</li>)}
                </ul>
              </section>
            )}
            <section aria-label="Modules and lessons" className="space-y-1">
              <h3 className="text-sm font-semibold">Modules, sections and lessons</h3>
              <CurriculumTree courseId={courseId} modules={d.modules} current={d.student.lastLessonId ?? undefined} readOnly />
            </section>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
}

export function CourseProgressPage() {
  const { courseId = "" } = useParams();
  const can = useAuth((s) => s.can);
  const [search, setSearch] = React.useState("");
  const [status, setStatus] = React.useState("");
  const [page, setPage] = React.useState(1);
  const [detail, setDetail] = React.useState<string | null>(null);
  const [exporting, setExporting] = React.useState(false);

  const filters = { q: search || undefined, status: status || undefined };
  const query = useQuery({
    queryKey: ["/courses", courseId, "progress", filters, page],
    queryFn: () => api.get<CourseProgress>(`/courses/${courseId}/progress`, { ...filters, page, pageSize: PAGE_SIZE }),
    placeholderData: keepPreviousData,
  });
  const data = query.data?.data;
  const total = Number(query.data?.meta?.total ?? 0);

  const exportCsv = async () => {
    setExporting(true);
    try {
      const { blob, filename, truncated } = await downloadFile(`/courses/${courseId}/progress/export`, filters);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = filename;
      link.click();
      URL.revokeObjectURL(url);
      if (truncated) toast.warning("Only the first 5,000 rows were exported. Narrow the filters to export the rest.");
      else toast.success("Export downloaded");
    } catch (e) {
      toast.error(errorMessage(e));
    } finally {
      setExporting(false);
    }
  };

  const columns = React.useMemo<DataColumn<StudentProgress>[]>(() => [
    { id: "student", header: "Student", cell: (r) => <span className="font-medium">{r.fullName}</span> },
    { id: "studentId", header: "Student ID", cell: (r) => r.enrollmentNo },
    { id: "group", header: "Batch / Section", cell: (r) => `${r.batchName}${r.sectionName ? ` / ${r.sectionName}` : ""}` },
    {
      id: "progress", header: "Course progress", className: "min-w-40",
      cell: (r) => (
        <div className="space-y-1">
          <ProgressBar percent={r.progressPercent} label={`${r.fullName} progress`} />
          <span className="text-xs text-muted-foreground">{r.progressPercent}%</span>
        </div>
      ),
    },
    { id: "lessons", header: "Completed lessons", cell: (r) => `${r.completedLessons} / ${r.totalLessons}` },
    { id: "status", header: "Status", cell: (r) => <Badge variant={STATUS_VARIANT[r.status]}>{STATUS_LABEL[r.status]}</Badge> },
    {
      id: "last", header: "Last accessed",
      cell: (r) => (
        <span title={r.lastLessonTitle ?? undefined} className="text-sm text-muted-foreground">{fmt(r.lastAccessedAt)}</span>
      ),
    },
    {
      id: "actions", header: "Actions",
      cell: (r) => (
        <Button size="sm" variant="outline" onClick={() => setDetail(r.studentId)}>
          <Eye /> View details
        </Button>
      ),
    },
  ], []);

  const s = data?.summary;
  return (
    <div className="space-y-5">
      <Breadcrumbs items={[{ label: "Courses", to: "/app/lms/courses" }, { label: data?.course.code ?? "Course" }, { label: "Progress" }]} />
      <PageHeader
        title={data?.course.title ?? "Course progress"}
        description="How the students assigned to this course are progressing, limited to the batches and sections you may view."
        actions={can(P.EXPORT_DATA) ? (
          <Button variant="outline" onClick={exportCsv} disabled={exporting}><Download /> {exporting ? "Exporting…" : "Export CSV"}</Button>
        ) : undefined}
      />
      <CourseTabs courseId={courseId} />

      {query.isError ? (
        <ErrorState error={query.error} onRetry={() => query.refetch()} />
      ) : (
        <>
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <SummaryCard label="Enrolled students" value={s?.enrolled ?? "—"} hint={s ? `${s.completionPercent}% completed` : undefined} />
            <SummaryCard label="Not started" value={s?.notStarted ?? "—"} />
            <SummaryCard label="In progress" value={s?.inProgress ?? "—"} />
            <SummaryCard label="Completed" value={s?.completed ?? "—"} />
          </div>

          <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
            <SearchBox value={search} onChange={(v) => { setSearch(v); setPage(1); }} placeholder="Search name or student ID…" />
            <Select aria-label="Status" value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }} className="w-full sm:w-48">
              <option value="">Status: all</option>
              <option value="not_started">Not started</option>
              <option value="in_progress">In progress</option>
              <option value="completed">Completed</option>
            </Select>
          </div>

          <DataTable
            columns={columns}
            rows={data?.students ?? []}
            rowKey={(r) => r.studentId}
            loading={query.isLoading}
            total={total}
            page={page}
            pageSize={PAGE_SIZE}
            onPageChange={setPage}
            emptyTitle={s && s.enrolled === 0 ? "No students to show" : "No students match these filters"}
            emptyDescription={s && s.enrolled === 0
              ? "Assign the course to a batch or section with active students. You only see students in batches and sections you may view."
              : undefined}
          />
        </>
      )}
      <StudentDetailDialog courseId={courseId} studentId={detail} onClose={() => setDetail(null)} />
    </div>
  );
}
