import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ClipboardCheck, Download, History, Loader2 } from "lucide-react";
import * as React from "react";
import { toast } from "sonner";
import { ErrorState } from "@/components/app/States";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog";
import { Input, Textarea } from "@/components/ui/form-controls";
import { Skeleton } from "@/components/ui/skeleton";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { fmtDateTime } from "@/features/lms/coursework/courseworkShared";
import { api, downloadFile, errorMessage } from "@/lib/api";
import { P } from "@/lib/permissions";
import { useAuth } from "@/stores/authStore";
import type { AssessmentDetail } from "./types";

interface Row {
  attemptId: string; studentName: string; enrollmentNo: string; attemptNo: number; status: string;
  submittedAt?: string | null; gradedAt?: string | null; score?: number | null; totalMarks: number;
  percent?: number | null; passed?: boolean | null; pendingManual: number; violationCount: number;
}
interface Gradebook {
  passPercent?: number | null;
  summary: { attempts: number; pendingGrading: number; graded: number; averagePercent?: number | null; passRate?: number | null; highestPercent?: number | null; lowestPercent?: number | null };
  rows: Row[];
}
interface HistoryRow { oldMarks?: number | null; newMarks: number; feedback?: string | null; gradedBy?: string | null; at: string }
interface SheetQuestion {
  questionId: string; section: string; qtype: string; stem: string; options: { position: number; text: string }[];
  yourAnswer: { choice?: number[]; blanks?: string[]; text?: string }; correctAnswer: { correct?: number[]; answers?: string[][] };
  marks: number; maxMarks: number; isCorrect?: boolean | null; manual: boolean; status: string;
  feedback?: string | null; gradedBy?: string | null; history: HistoryRow[];
}
interface Sheet { attempt: Row; questions: SheetQuestion[] }

const STATUS: Record<string, string> = {
  submitted: "Waiting for grading", auto_submitted: "Waiting (time up)", graded: "Graded", terminated: "Terminated",
};

function Summary({ s }: { s: Gradebook["summary"] }) {
  const items: [string, string][] = [
    ["Finished attempts", String(s.attempts)], ["Waiting for grading", String(s.pendingGrading)],
    ["Average score", s.averagePercent != null ? `${s.averagePercent}%` : "—"], ["Pass rate", s.passRate != null ? `${s.passRate}%` : "—"],
  ];
  return (
    <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">
      {items.map(([k, v]) => (
        <div key={k} className="rounded-lg border border-border bg-card p-3">
          <dt className="text-xs text-muted-foreground">{k}</dt>
          <dd className="text-2xl font-semibold tabular-nums">{v}</dd>
        </div>
      ))}
    </dl>
  );
}

function answerText(q: SheetQuestion): string {
  const a = q.yourAnswer ?? {};
  if (q.qtype === "descriptive" || q.qtype === "short_answer") return a.text?.trim() || "No answer";
  if (q.qtype === "fill_blank") return (a.blanks ?? []).filter((b) => b.trim()).join(" · ") || "No answer";
  const picked = (a.choice ?? []).map((p) => q.options.find((o) => o.position === p)?.text ?? `#${p}`);
  return picked.join(", ") || "No answer";
}

function QuestionGrader({ assessmentId, attemptId, q, onSaved }: { assessmentId: string; attemptId: string; q: SheetQuestion; onSaved: () => void }) {
  const [marks, setMarks] = React.useState(q.status === "pending_manual" ? "" : String(q.marks));
  const [feedback, setFeedback] = React.useState(q.feedback ?? "");
  const save = useMutation({
    mutationFn: () => api.put(`/assessments/${assessmentId}/attempts/${attemptId}/grades/${q.questionId}`, { marks: Number(marks), feedback: feedback.trim() || null }),
    onSuccess: () => { toast.success("Grade saved"); onSaved(); },
    onError: (e) => toast.error(errorMessage(e)),
  });
  const n = Number(marks);
  const invalid = marks.trim() === "" || Number.isNaN(n) || n < 0 || n > q.maxMarks;
  return (
    <div className="space-y-2 rounded-md bg-muted/40 p-3">
      <div className="flex flex-wrap items-end gap-3">
        <label className="text-sm">
          <span className="mb-1 block text-xs text-muted-foreground">Marks (0 – {q.maxMarks})</span>
          <Input className="w-28" type="number" min={0} max={q.maxMarks} step="0.5" value={marks} onChange={(e) => setMarks(e.target.value)} />
        </label>
        <Button size="sm" disabled={invalid || save.isPending} onClick={() => save.mutate()}>
          {save.isPending && <Loader2 className="size-4 animate-spin" aria-hidden />} {q.status === "pending_manual" ? "Save grade" : "Save regrade"}
        </Button>
      </div>
      <label className="block text-sm">
        <span className="mb-1 block text-xs text-muted-foreground">Feedback for the student (optional)</span>
        <Textarea rows={2} maxLength={4000} value={feedback} onChange={(e) => setFeedback(e.target.value)} />
      </label>
      {q.history.length > 0 && (
        <details className="text-xs text-muted-foreground">
          <summary className="flex cursor-pointer items-center gap-1"><History className="size-3" aria-hidden /> Grading history ({q.history.length})</summary>
          <ul className="mt-1 space-y-0.5">
            {q.history.map((h, i) => (
              <li key={i}>{fmtDateTime(h.at)} · {h.gradedBy ?? "—"}: {h.oldMarks != null ? `${h.oldMarks} → ` : ""}{h.newMarks}{h.feedback ? ` · “${h.feedback}”` : ""}</li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}

function SheetDialog({ assessmentId, attemptId, canGrade, onClose }: { assessmentId: string; attemptId: string | null; canGrade: boolean; onClose: () => void }) {
  const qc = useQueryClient();
  const q = useQuery({
    queryKey: ["assessments", assessmentId, "grading", attemptId],
    enabled: !!attemptId,
    queryFn: async () => (await api.get<Sheet>(`/assessments/${assessmentId}/attempts/${attemptId}/grading`)).data,
  });
  const refresh = () => {
    void qc.invalidateQueries({ queryKey: ["assessments", assessmentId, "grading"] });
    void qc.invalidateQueries({ queryKey: ["assessments", assessmentId, "gradebook"] });
  };
  const a = q.data?.attempt;
  return (
    <Dialog open={!!attemptId} onOpenChange={(o) => !o && onClose()}>
      <DialogContent wide>
        <DialogTitle>{a ? `${a.studentName} · attempt ${a.attemptNo}` : "Grade attempt"}</DialogTitle>
        <DialogDescription>
          Objective questions were scored automatically. Descriptive answers are graded here; a regrade keeps the earlier mark in the history.
        </DialogDescription>
        {q.isLoading && <Skeleton className="h-40 w-full" />}
        {q.isError && <ErrorState error={q.error} onRetry={() => void q.refetch()} />}
        {a && q.data && (
          <>
            <p className="text-sm">
              Score <strong className="tabular-nums">{a.score ?? "—"} / {a.totalMarks}</strong>
              {a.percent != null && ` (${a.percent}%)`}
              {a.pendingManual > 0 ? <Badge className="ml-2" variant="warning">{a.pendingManual} waiting</Badge> : a.passed != null && <Badge className="ml-2" variant={a.passed ? "success" : "danger"}>{a.passed ? "Passed" : "Not passed"}</Badge>}
            </p>
            <ol className="max-h-[55vh] space-y-3 overflow-y-auto pr-1">
              {q.data.questions.map((x, i) => (
                <li key={x.questionId} className="space-y-2 rounded-lg border border-border p-3">
                  <div className="flex items-start justify-between gap-2">
                    <p className="text-sm font-medium"><span className="text-muted-foreground">Q{i + 1}.</span> {x.stem}</p>
                    <Badge variant={x.manual ? (x.status === "pending_manual" ? "warning" : "info") : x.isCorrect ? "success" : "neutral"}>
                      {x.manual ? (x.status === "pending_manual" ? "Needs grading" : "Hand-graded") : "Auto"} · {x.marks}/{x.maxMarks}
                    </Badge>
                  </div>
                  <p className="whitespace-pre-wrap rounded-md border border-border bg-card p-2 text-sm"><span className="mb-1 block text-xs text-muted-foreground">Student's answer</span>{answerText(x)}</p>
                  {x.manual && canGrade && <QuestionGrader key={`${x.questionId}-${x.history.length}`} assessmentId={assessmentId} attemptId={a.attemptId} q={x} onSaved={refresh} />}
                  {x.manual && !canGrade && x.feedback && <p className="text-xs text-muted-foreground">Feedback: {x.feedback}</p>}
                </li>
              ))}
            </ol>
          </>
        )}
      </DialogContent>
    </Dialog>
  );
}

async function saveCsv(path: string) {
  const { blob, filename } = await downloadFile(path);
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
  toast.success("Export downloaded");
}

export function GradingTab({ detail }: { detail: AssessmentDetail }) {
  const can = useAuth((s) => s.can);
  const [open, setOpen] = React.useState<string | null>(null);
  const [filter, setFilter] = React.useState<"all" | "pending">("all");
  const [exporting, setExporting] = React.useState(false);
  const q = useQuery({
    queryKey: ["assessments", detail.id, "gradebook"],
    queryFn: async () => (await api.get<Gradebook>(`/assessments/${detail.id}/gradebook`)).data,
    refetchInterval: detail.status === "published" ? 30_000 : false,
  });
  if (q.isLoading) return <Skeleton className="h-40 w-full" />;
  if (q.isError || !q.data) return <ErrorState error={q.error} onRetry={() => void q.refetch()} />;
  const g = q.data;
  const rows = filter === "pending" ? g.rows.filter((r) => r.pendingManual > 0) : g.rows;
  const canGrade = can(P.ASSESSMENT_MANAGE);

  return (
    <div className="space-y-4">
      <Summary s={g.summary} />
      {g.summary.pendingGrading > 0 && (
        <Alert>
          <ClipboardCheck className="mr-1 inline size-4" aria-hidden />
          {g.summary.pendingGrading} attempt{g.summary.pendingGrading === 1 ? "" : "s"} contain descriptive answers waiting for a grade. Students see “awaiting grading” until every answer is graded, then the result updates and they are notified.
        </Alert>
      )}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex gap-1" role="group" aria-label="Filter attempts">
          <Button size="sm" variant={filter === "all" ? "default" : "outline"} onClick={() => setFilter("all")}>All ({g.rows.length})</Button>
          <Button size="sm" variant={filter === "pending" ? "default" : "outline"} onClick={() => setFilter("pending")}>Needs grading ({g.summary.pendingGrading})</Button>
        </div>
        {can(P.EXPORT_DATA) && g.rows.length > 0 && (
          <Button size="sm" variant="outline" disabled={exporting} onClick={() => {
            setExporting(true);
            saveCsv(`/assessments/${detail.id}/gradebook/export`).catch((e) => toast.error(errorMessage(e))).finally(() => setExporting(false));
          }}>
            {exporting ? <Loader2 className="size-4 animate-spin" aria-hidden /> : <Download className="size-4" aria-hidden />} Export CSV
          </Button>
        )}
      </div>
      {rows.length === 0 ? (
        <p className="rounded-lg border border-dashed border-border p-8 text-center text-sm text-muted-foreground">
          {g.rows.length === 0 ? "No student has finished this assessment yet." : "Nothing is waiting for grading."}
        </p>
      ) : (
        <div className="rounded-lg border border-border bg-card">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Student</TableHead><TableHead>Attempt</TableHead><TableHead>Status</TableHead>
                <TableHead>Score</TableHead><TableHead>Result</TableHead><TableHead><span className="sr-only">Open</span></TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {rows.map((x) => (
                <TableRow key={x.attemptId}>
                  <TableCell><p className="font-medium">{x.studentName}</p><p className="text-xs text-muted-foreground">{x.enrollmentNo}</p></TableCell>
                  <TableCell className="tabular-nums">#{x.attemptNo}<p className="text-xs text-muted-foreground">{x.submittedAt ? fmtDateTime(x.submittedAt) : ""}</p></TableCell>
                  <TableCell><Badge variant={x.pendingManual > 0 ? "warning" : x.status === "terminated" ? "danger" : "neutral"}>{x.pendingManual > 0 ? `${x.pendingManual} to grade` : STATUS[x.status] ?? x.status}</Badge></TableCell>
                  <TableCell className="tabular-nums">{x.score ?? "—"} / {x.totalMarks}{x.percent != null && <span className="text-xs text-muted-foreground"> ({x.percent}%)</span>}</TableCell>
                  <TableCell>{x.pendingManual > 0 || x.passed == null ? <span className="text-xs text-muted-foreground">—</span> : <Badge variant={x.passed ? "success" : "danger"}>{x.passed ? "Passed" : "Not passed"}</Badge>}</TableCell>
                  <TableCell><Button size="sm" variant={x.pendingManual > 0 && canGrade ? "default" : "outline"} onClick={() => setOpen(x.attemptId)}>{x.pendingManual > 0 && canGrade ? "Grade" : "View"}</Button></TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
      <SheetDialog assessmentId={detail.id} attemptId={open} canGrade={canGrade} onClose={() => setOpen(null)} />
    </div>
  );
}
