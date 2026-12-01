import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, Eye, FileSearch } from "lucide-react";
import * as React from "react";
import { Link, useParams } from "react-router-dom";
import { toast } from "sonner";
import { Breadcrumbs, PageHeader, SearchBox } from "@/components/app/Common";
import { DataTable, type DataColumn } from "@/components/app/DataTable";
import { ErrorState } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input, Label, Select, Textarea } from "@/components/ui/form-controls";
import { Skeleton } from "@/components/ui/skeleton";
import { formatBytes } from "@/features/lms/builder/builderTypes";
import { MarkdownView } from "@/features/lms/builder/MarkdownView";
import {
  fmtDateTime, LifecycleBadge, openFile, PREVIEWABLE, STATUS_LABEL, SubmissionBadge,
  type Assignment, type Attempt, type Score, type SubmissionStatus,
} from "@/features/lms/coursework/courseworkShared";
import { api, errorMessage } from "@/lib/api";

interface Row {
  studentId: string;
  fullName: string;
  enrollmentNo: string;
  batchName: string;
  sectionName?: string | null;
  status: SubmissionStatus;
  attempts: number;
  latestSubmissionId?: string | null;
  submittedAt?: string | null;
  isLate: boolean;
  marks?: number | null;
}
interface Summary {
  enrolled: number; notSubmitted: number; submitted: number; awaitingReview: number; underReview: number;
  evaluated: number; late: number; pendingEvaluation: number; submissionPercent: number; averageMarks?: number | null;
}
interface ListOut { assignment: Assignment; summary: Summary; students: Row[] }
interface Detail { assignment: Assignment; student: Row; attempts: Attempt[] }
interface Revision {
  revision: number; marks?: number | null; feedback?: string | null; released: boolean; reason?: string | null;
  evaluatedByName?: string | null; createdAt: string; scores: Score[];
}

const PAGE_SIZE = 20;

function Stat({ label, value, tone }: { label: string; value: number | string; tone?: "warn" | "good" }) {
  return (
    <div className="rounded-lg border border-border bg-card px-3.5 py-3 shadow-sm">
      <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">{label}</p>
      <p className={`mt-0.5 text-xl font-semibold tabular-nums ${tone === "warn" ? "text-warning-text" : tone === "good" ? "text-success-text" : ""}`}>{value}</p>
    </div>
  );
}

function FileRow({ courseId, file }: { courseId: string; file: Attempt["files"][number] }) {
  const open = (purpose: "view" | "preview" | "download") =>
    openFile(`/courses/${courseId}/files/${file.id}/access`, purpose).catch((e) => toast.error(errorMessage(e)));
  return (
    <li className="flex items-center gap-2 text-sm">
      <span className="min-w-0 flex-1 truncate">{file.filename}</span>
      <span className="text-xs text-muted-foreground">{formatBytes(file.sizeBytes)}</span>
      {PREVIEWABLE.includes(file.extension) && (
        <Button size="sm" variant="ghost" onClick={() => open(file.inline ? "view" : "preview")}><FileSearch /> Preview</Button>
      )}
      <Button size="sm" variant="outline" onClick={() => open("download")}><Download /> Download</Button>
    </li>
  );
}

function History({ assignmentId, submissionId }: { assignmentId: string; submissionId: string }) {
  const [open, setOpen] = React.useState(false);
  const q = useQuery({
    queryKey: ["/coursework", assignmentId, "evaluations", submissionId],
    enabled: open,
    queryFn: async () => (await api.get<Revision[]>(`/coursework/${assignmentId}/submissions/${submissionId}/evaluations`)).data,
  });
  return (
    <details onToggle={(e) => setOpen((e.target as HTMLDetailsElement).open)} className="text-sm">
      <summary className="cursor-pointer font-medium">Evaluation history</summary>
      <div className="mt-2 space-y-2">
        {q.isLoading && <Skeleton className="h-16 w-full" />}
        {q.isError && <ErrorState error={q.error} onRetry={() => q.refetch()} />}
        {q.data?.length === 0 && <p className="text-muted-foreground">No evaluation saved yet.</p>}
        {q.data?.map((r) => (
          <div key={r.revision} className="rounded-md border border-border p-2.5">
            <p className="text-xs text-muted-foreground">
              Revision {r.revision} · {r.released ? "returned" : "draft"} · {r.evaluatedByName ?? "—"} · {fmtDateTime(r.createdAt)}
            </p>
            <p>Marks: <strong>{r.marks ?? "—"}</strong>{r.feedback ? <> · {r.feedback}</> : null}</p>
            {r.scores.length > 0 && <p className="text-xs text-muted-foreground">{r.scores.map((s) => `${s.title}: ${s.marks}/${s.maxMarks}`).join(" · ")}</p>}
            {r.reason && <p className="text-xs italic">Reason: {r.reason}</p>}
          </div>
        ))}
      </div>
    </details>
  );
}

/** Review of the LATEST attempt; earlier attempts are shown read-only above the evaluation. */
function ReviewDialog({
  assignmentId, studentId, onClose, onChanged,
}: { assignmentId: string; studentId: string | null; onClose: () => void; onChanged: () => void }) {
  const qc = useQueryClient();
  const key = ["/coursework", assignmentId, "student", studentId];
  const q = useQuery({
    queryKey: key,
    enabled: !!studentId,
    queryFn: async () => (await api.get<Detail>(`/coursework/${assignmentId}/submissions/students/${studentId}`)).data,
  });
  const d = q.data;
  const latest = d?.attempts[d.attempts.length - 1];
  const rubric = d?.assignment.rubric ?? [];
  const max = d?.assignment.maxMarks ?? 0;
  const [marks, setMarks] = React.useState("");
  const [feedback, setFeedback] = React.useState("");
  const [scores, setScores] = React.useState<Record<string, { marks: string; comment: string }>>({});
  const [reason, setReason] = React.useState("");
  const [error, setError] = React.useState<string | null>(null);
  React.useEffect(() => {
    setMarks(latest?.marks != null ? String(latest.marks) : "");
    setFeedback(latest?.feedback ?? "");
    setScores(Object.fromEntries((latest?.scores ?? []).map((s) => [s.criterionId, { marks: String(s.marks), comment: s.comment ?? "" }])));
    setReason("");
    setError(null);
  }, [latest?.id, latest?.marks, latest?.feedback, latest?.scores]);

  const total = rubric.reduce((sum, c) => sum + (Number(scores[c.id!]?.marks) || 0), 0);
  const returned = latest?.status === "evaluated";

  const save = useMutation({
    mutationFn: async (release: boolean) => {
      let body: Record<string, unknown>;
      if (rubric.length) {
        const given = rubric.filter((c) => scores[c.id!]?.marks?.trim());
        for (const c of given) {
          const v = Number(scores[c.id!].marks);
          if (!Number.isFinite(v) || v < 0) throw new Error(`Enter valid marks for "${c.title}".`);
          if (v > c.maxMarks) throw new Error(`"${c.title}" is worth at most ${c.maxMarks} marks.`);
        }
        if (release && given.length !== rubric.length) throw new Error("Score every criterion before returning the result.");
        body = { scores: given.map((c) => ({ criterionId: c.id, marks: Number(scores[c.id!].marks), comment: scores[c.id!].comment.trim() || null })) };
      } else {
        const value = marks.trim() === "" ? null : Number(marks);
        if (value !== null && (!Number.isFinite(value) || value < 0)) throw new Error("Enter valid marks.");
        if (value !== null && value > max) throw new Error(`Marks cannot exceed the maximum of ${max}.`);
        if (release && value === null) throw new Error("Enter the marks before returning the result.");
        body = { marks: value };
      }
      if (returned && reason.trim().length < 3) throw new Error("Give a reason for changing a result that was already returned.");
      return (await api.put<Attempt>(`/coursework/${assignmentId}/submissions/${latest!.id}/evaluation`, { ...body, feedback, release, reason: reason.trim() || null })).data;
    },
    onSuccess: (_a, release) => {
      toast.success(returned ? "Result updated" : release ? "Result returned to the student" : "Evaluation saved");
      qc.invalidateQueries({ queryKey: key });
      qc.invalidateQueries({ queryKey: ["/coursework", assignmentId, "evaluations"] });
      onChanged();
    },
    onError: (e) => setError(errorMessage(e)),
  });

  return (
    <Dialog open={!!studentId} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-h-[92vh] max-w-4xl overflow-y-auto">
        <DialogHeader>
          <DialogTitle>{d ? d.student.fullName : "Submission"}</DialogTitle>
          <DialogDescription>
            {d ? `${d.student.enrollmentNo} · ${d.student.batchName}${d.student.sectionName ? ` / ${d.student.sectionName}` : ""} · ${d.assignment.title}` : "Loading…"}
          </DialogDescription>
        </DialogHeader>
        {q.isError ? (
          <ErrorState error={q.error} onRetry={() => q.refetch()} />
        ) : !d ? (
          <Skeleton className="h-64 w-full" />
        ) : d.attempts.length === 0 ? (
          <p className="rounded-md border border-dashed border-border p-6 text-center text-sm text-muted-foreground">
            This student has not submitted yet{d.student.status === "overdue" ? " and the deadline has passed" : ""}.
          </p>
        ) : (
          <div className="grid gap-4 lg:grid-cols-[1.2fr_1fr]">
            <div className="space-y-3">
              {d.attempts.map((a, i) => {
                const isLatest = i === d.attempts.length - 1;
                return (
                  <section key={a.id} className="space-y-2 rounded-md border border-border p-3" aria-label={`Attempt ${a.attemptNo}`}>
                    <div className="flex flex-wrap items-center gap-2 text-sm">
                      <span className="font-semibold">Attempt {a.attemptNo}</span>
                      {isLatest && <Badge variant="primary">Latest</Badge>}
                      <SubmissionBadge status={a.status} />
                      {a.isLate && <Badge variant="warning">Late</Badge>}
                      <span className="text-xs text-muted-foreground">{fmtDateTime(a.submittedAt)}</span>
                    </div>
                    {a.textResponse && <p className="max-h-72 overflow-y-auto whitespace-pre-wrap break-words rounded-md bg-muted/50 p-3 text-sm">{a.textResponse}</p>}
                    {a.files.length > 0 && <ul className="space-y-1.5">{a.files.map((f) => <FileRow key={f.id} courseId={d.assignment.courseId} file={f} />)}</ul>}
                    {!a.textResponse && a.files.length === 0 && <p className="text-sm text-muted-foreground">Empty submission.</p>}
                    {!isLatest && a.marks != null && <p className="text-xs text-muted-foreground">Marks given: {a.marks} / {max}</p>}
                  </section>
                );
              })}
            </div>

            <section className="h-fit space-y-3 rounded-md border border-primary/30 bg-accent/30 p-3" aria-label="Evaluation">
              <div className="flex items-baseline justify-between">
                <h3 className="text-sm font-semibold">Evaluate latest attempt</h3>
                {returned && <Badge variant="success">Returned</Badge>}
              </div>
              {rubric.length > 0 ? (
                <div className="space-y-3">
                  {rubric.map((c) => (
                    <div key={c.id} className="space-y-1.5 rounded-md border border-border bg-card p-2.5">
                      <div className="flex items-baseline justify-between gap-2">
                        <Label htmlFor={`sc-${c.id}`}>{c.title}</Label>
                        <span className="text-xs text-muted-foreground">max {c.maxMarks}</span>
                      </div>
                      {c.description && <p className="text-xs text-muted-foreground">{c.description}</p>}
                      <div className="grid grid-cols-[5.5rem_1fr] gap-2">
                        <Input id={`sc-${c.id}`} type="number" min={0} max={c.maxMarks} step="0.5" value={scores[c.id!]?.marks ?? ""}
                          onChange={(e) => setScores((s) => ({ ...s, [c.id!]: { marks: e.target.value, comment: s[c.id!]?.comment ?? "" } }))} />
                        <Input aria-label={`Comment on ${c.title}`} placeholder="Comment (optional)" maxLength={1000} value={scores[c.id!]?.comment ?? ""}
                          onChange={(e) => setScores((s) => ({ ...s, [c.id!]: { marks: s[c.id!]?.marks ?? "", comment: e.target.value } }))} />
                      </div>
                    </div>
                  ))}
                  <p className="text-sm font-medium" aria-live="polite">Total: <span className="tabular-nums">{total} / {max}</span></p>
                </div>
              ) : (
                <div className="space-y-1.5">
                  <Label htmlFor="ev-marks">Marks (out of {max})</Label>
                  <Input id="ev-marks" type="number" min={0} max={max} step="0.5" value={marks} onChange={(e) => setMarks(e.target.value)} />
                </div>
              )}
              <div className="space-y-1.5">
                <Label htmlFor="ev-fb">Overall feedback</Label>
                <Textarea id="ev-fb" rows={4} value={feedback} onChange={(e) => setFeedback(e.target.value)} placeholder="What went well, what to improve…" />
              </div>
              {returned && (
                <div className="space-y-1.5">
                  <Label htmlFor="ev-reason">Reason for the change</Label>
                  <Input id="ev-reason" value={reason} maxLength={500} onChange={(e) => setReason(e.target.value)} placeholder="Required; kept in the evaluation history" />
                </div>
              )}
              {error && <p role="alert" className="rounded-md bg-danger-subtle px-3 py-2 text-sm text-danger-text">{error}</p>}
              <div className="flex flex-wrap justify-end gap-2">
                {!returned && <Button variant="outline" loading={save.isPending && save.variables === false} onClick={() => save.mutate(false)}>Save draft</Button>}
                <Button loading={save.isPending && save.variables === true} onClick={() => save.mutate(true)}>{returned ? "Update result" : "Return to student"}</Button>
              </div>
              {latest && <History assignmentId={assignmentId} submissionId={latest.id} />}
            </section>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
}

export function AssignmentSubmissionsPage() {
  const { courseId = "", assignmentId = "" } = useParams();
  const qc = useQueryClient();
  const [search, setSearch] = React.useState("");
  const [status, setStatus] = React.useState("");
  const [late, setLate] = React.useState(false);
  const [page, setPage] = React.useState(1);
  const [review, setReview] = React.useState<string | null>(null);

  const filters = { q: search || undefined, status: status || undefined, late: late ? "true" : undefined };
  const query = useQuery({
    queryKey: ["/coursework", assignmentId, "submissions", filters, page],
    queryFn: () => api.get<ListOut>(`/coursework/${assignmentId}/submissions`, { ...filters, page, pageSize: PAGE_SIZE }),
    placeholderData: keepPreviousData,
  });
  const data = query.data?.data;
  const total = Number(query.data?.meta?.total ?? 0);
  const s = data?.summary;
  const a = data?.assignment;

  const columns = React.useMemo<DataColumn<Row>[]>(() => [
    { id: "student", header: "Student", cell: (r) => <span className="font-medium">{r.fullName}</span> },
    { id: "sid", header: "Student ID", cell: (r) => r.enrollmentNo },
    { id: "group", header: "Batch / Section", cell: (r) => `${r.batchName}${r.sectionName ? ` / ${r.sectionName}` : ""}` },
    {
      id: "status", header: "Status",
      cell: (r) => (
        <span className="flex flex-wrap items-center gap-1.5">
          <SubmissionBadge status={r.status} />
          {r.isLate && <Badge variant="warning">Late</Badge>}
        </span>
      ),
    },
    { id: "attempts", header: "Attempts", cell: (r) => r.attempts },
    { id: "submitted", header: "Submitted", cell: (r) => <span className="text-sm text-muted-foreground">{fmtDateTime(r.submittedAt)}</span> },
    { id: "marks", header: "Marks", cell: (r) => (r.marks != null ? `${r.marks} / ${a?.maxMarks ?? ""}` : "—") },
    {
      id: "actions", header: "Actions",
      cell: (r) => (
        <Button size="sm" variant="outline" onClick={() => setReview(r.studentId)}>
          <Eye /> {r.status === "evaluated" ? "View" : r.attempts ? "Review" : "Details"}
        </Button>
      ),
    },
  ], [a?.maxMarks]);

  return (
    <div className="space-y-4">
      <Breadcrumbs items={[{ label: "Courses", to: "/app/lms/courses" }, { label: "Assignments", to: `/app/lms/courses/${courseId}/assignments` }, { label: a?.title ?? "Submissions" }]} />
      <PageHeader
        title={a?.title ?? "Submissions"}
        description={a ? `Maximum marks ${a.maxMarks} · Due ${a.dueAt ? fmtDateTime(a.dueAt) : "no deadline"} · only students in the batches and sections you may view.` : undefined}
        actions={
          <>
            {a && <LifecycleBadge status={a.status} />}
            <Button asChild variant="outline"><Link to={`/app/lms/courses/${courseId}/assignments`}>All assignments</Link></Button>
          </>
        }
      />
      {a?.instructions && (
        <details className="rounded-lg border border-border bg-card px-3 py-2">
          <summary className="cursor-pointer text-sm font-medium">Assignment instructions</summary>
          <div className="mt-2"><MarkdownView source={a.instructions} /></div>
        </details>
      )}

      {query.isError ? (
        <ErrorState error={query.error} onRetry={() => query.refetch()} />
      ) : (
        <>
          <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4 xl:grid-cols-8">
            <Stat label="Eligible" value={s?.enrolled ?? "—"} />
            <Stat label="Submitted" value={s ? `${s.submitted} (${s.submissionPercent}%)` : "—"} />
            <Stat label="Pending" value={s?.notSubmitted ?? "—"} />
            <Stat label="Late" value={s?.late ?? "—"} tone={s && s.late > 0 ? "warn" : undefined} />
            <Stat label="To evaluate" value={s?.pendingEvaluation ?? "—"} tone={s && s.pendingEvaluation > 0 ? "warn" : undefined} />
            <Stat label="Evaluated" value={s?.evaluated ?? "—"} tone="good" />
            <Stat label="Under review" value={s?.underReview ?? "—"} />
            <Stat label="Average marks" value={s?.averageMarks != null ? `${s.averageMarks} / ${a?.maxMarks}` : "—"} />
          </div>
          <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
            <SearchBox value={search} onChange={(v) => { setSearch(v); setPage(1); }} placeholder="Search name or student ID…" />
            <Select aria-label="Status" value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }} className="w-full sm:w-52">
              <option value="">Status: all</option>
              <option value="pending_evaluation">Needs evaluation</option>
              {(Object.keys(STATUS_LABEL) as SubmissionStatus[]).map((k) => <option key={k} value={k}>{STATUS_LABEL[k]}</option>)}
            </Select>
            <label className="flex items-center gap-2 text-sm">
              <input type="checkbox" className="size-4 accent-primary" checked={late} onChange={(e) => { setLate(e.target.checked); setPage(1); }} /> Late only
            </label>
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
            emptyDescription={s && s.enrolled === 0 ? "Assign the course to a batch or section with active students." : undefined}
          />
        </>
      )}
      <ReviewDialog
        assignmentId={assignmentId}
        studentId={review}
        onClose={() => setReview(null)}
        onChanged={() => {
          qc.invalidateQueries({ queryKey: ["/coursework", assignmentId, "submissions"] });
          qc.invalidateQueries({ queryKey: ["/courses", courseId, "coursework"] });
        }}
      />
    </div>
  );
}
