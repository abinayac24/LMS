import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Calculator, Clock, FileQuestion, Loader2, PlayCircle, RotateCcw, ShieldCheck } from "lucide-react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { toast } from "sonner";
import { Breadcrumbs } from "@/components/app/Common";
import { ErrorState } from "@/components/app/States";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { MarkdownView } from "@/features/lms/builder/MarkdownView";
import { fmtDateTime } from "@/features/lms/coursework/courseworkShared";
import { api, errorMessage } from "@/lib/api";
import { cn } from "@/lib/utils";
import { TYPE_LABEL, type AttemptState, type LearnAssessmentDetail } from "./studentTypes";

const REVIEW_TEXT: Record<string, string> = {
  score_only: "You will see your score after you submit. Correct answers are not shown.",
  after_deadline: "You will see your score after you submit. Correct answers are shown after the assessment closes.",
  immediately: "You will see your score and the correct answers as soon as you submit.",
};

function Fact({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="rounded-lg border border-border bg-card px-3.5 py-3">
      <p className="text-xs text-muted-foreground">{label}</p>
      <p className="text-sm font-semibold">{value}</p>
    </div>
  );
}

export function StudentAssessmentDetailPage() {
  const { assessmentId = "" } = useParams();
  const nav = useNavigate();
  const qc = useQueryClient();
  const q = useQuery({
    queryKey: ["/learn/assessments", assessmentId],
    queryFn: async () => (await api.get<LearnAssessmentDetail>(`/learn/assessments/${assessmentId}`)).data,
  });
  const start = useMutation({
    mutationFn: async () => (await api.post<AttemptState>(`/learn/assessments/${assessmentId}/start`)).data,
    onSuccess: (attempt) => {
      void qc.invalidateQueries({ queryKey: ["/learn/assessments"] });
      nav(`/student/assessments/attempt/${attempt.id}`);
    },
    onError: (e) => { toast.error(errorMessage(e)); void q.refetch(); },
  });

  if (q.isLoading) return <div className="space-y-3"><Skeleton className="h-8 w-64" /><Skeleton className="h-48 w-full" /></div>;
  if (q.isError || !q.data) return <ErrorState error={q.error} onRetry={() => void q.refetch()} />;
  const a = q.data;
  const proctor = a.proctoring as Record<string, unknown>;
  const canStart = a.state === "available" || a.state === "in_progress";

  return (
    <div className="mx-auto max-w-3xl space-y-5">
      <Breadcrumbs items={[{ label: "Assessments", to: "/student/assessments" }, { label: a.title }]} />
      <header className="space-y-2">
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant="primary">{TYPE_LABEL[a.atype] ?? a.atype}</Badge>
          {a.courseTitle && <Badge variant="outline">{a.courseCode} · {a.courseTitle}</Badge>}
        </div>
        <h1 className="text-2xl font-semibold tracking-tight">{a.title}</h1>
      </header>

      <section className="grid gap-3 sm:grid-cols-3" aria-label="Assessment details">
        <Fact label="Questions" value={a.questionCount} />
        <Fact label="Total marks" value={a.totalMarks} />
        <Fact label="Time limit" value={a.durationMinutes ? `${a.durationMinutes} minutes` : "No limit"} />
        <Fact label="Attempts" value={`${a.attemptsUsed} of ${a.maxAttempts} used`} />
        <Fact label="Pass mark" value={a.passPercent != null ? `${a.passPercent}%` : "None"} />
        <Fact label="Opens / closes" value={<span className="font-normal">{a.openAt ? fmtDateTime(a.openAt) : "Open now"} → {a.closeAt ? fmtDateTime(a.closeAt) : "no end"}</span>} />
      </section>

      <section className="space-y-2 rounded-lg border border-border bg-card p-4 text-sm">
        <h2 className="font-semibold">Before you begin</h2>
        <ul className="space-y-1.5 text-muted-foreground">
          <li className="flex gap-2"><Clock className="mt-0.5 size-4 shrink-0" aria-hidden /> The timer runs on the server. It keeps counting if you close the page, and your attempt is submitted automatically when time is up.</li>
          <li className="flex gap-2"><RotateCcw className="mt-0.5 size-4 shrink-0" aria-hidden /> Your answers save automatically. If you lose your connection or refresh, you can resume where you stopped.</li>
          {a.negativeMarking > 0 && <li className="flex gap-2"><FileQuestion className="mt-0.5 size-4 shrink-0" aria-hidden /> Negative marking applies: a wrong answer loses {Math.round(a.negativeMarking * 100)}% of that question's marks. Unanswered questions lose nothing.</li>}
          {a.calculator !== "off" && <li className="flex gap-2"><Calculator className="mt-0.5 size-4 shrink-0" aria-hidden /> A {a.calculator} calculator is available during the test.</li>}
          {proctor?.enabled === true && (
            <li className="flex gap-2">
              <ShieldCheck className="mt-0.5 size-4 shrink-0" aria-hidden />
              <span>
                <strong className="text-foreground">This assessment is proctored in your browser.</strong> Rules:
                <span className="mt-1 block">
                  {proctor.fullscreen === true && <span className="block">• Stay in full-screen mode.</span>}
                  {proctor.detectTabSwitch === true && <span className="block">• Do not switch tabs or windows.</span>}
                  {proctor.blockClipboard === true && <span className="block">• Copy, cut and paste are turned off.</span>}
                  {proctor.blockContextMenu === true && <span className="block">• The right-click menu is turned off.</span>}
                  <span className="block">• Each breach is a warning. After <strong className="text-foreground">{String(proctor.maxViolations ?? 3)}</strong> warnings your attempt ends and is submitted automatically.</span>
                  <span className="block">• Open the test in one tab only. Everything is recorded for your instructor.</span>
                </span>
              </span>
            </li>
          )}
          <li>{REVIEW_TEXT[a.reviewPolicy]}</li>
        </ul>
      </section>

      {a.instructions && (
        <section className="rounded-lg border border-border bg-card p-4">
          <h2 className="mb-1 text-sm font-semibold">Instructions</h2>
          <MarkdownView source={a.instructions} />
        </section>
      )}

      {canStart ? (
        <Button size="lg" onClick={() => start.mutate()} disabled={start.isPending}>
          {start.isPending ? <Loader2 className="size-4 animate-spin" aria-hidden /> : <PlayCircle className="size-4" aria-hidden />}
          {a.state === "in_progress" ? "Resume attempt" : a.attemptsUsed > 0 ? "Start another attempt" : "Start assessment"}
        </Button>
      ) : (
        <Alert>
          {a.state === "upcoming" ? `This assessment opens ${fmtDateTime(a.openAt)}.`
            : a.state === "missed" ? "This assessment is closed and you did not attempt it."
            : "You have used all your attempts or the assessment has closed."}
        </Alert>
      )}

      {a.attempts.length > 0 && (
        <section className="space-y-2">
          <h2 className="text-sm font-semibold">Your attempts</h2>
          <ul className="divide-y divide-border rounded-lg border border-border bg-card">
            {a.attempts.map((t) => (
              <li key={t.id} className="flex flex-wrap items-center gap-3 px-4 py-3 text-sm">
                <span className="font-medium">Attempt {t.attemptNo}</span>
                <Badge variant={t.status === "in_progress" ? "warning" : "neutral"}>{t.status.replace("_", " ")}</Badge>
                {t.status !== "in_progress" && <span>{t.score ?? "—"} / {t.totalMarks}{t.percent != null && ` (${t.percent}%)`}</span>}
                {t.passed != null && <span className={cn("font-medium", t.passed ? "text-success-text" : "text-danger-text")}>{t.passed ? "Passed" : "Not passed"}</span>}
                <span className="ml-auto text-xs text-muted-foreground">{fmtDateTime(t.submittedAt ?? t.startedAt)}</span>
                {t.status !== "in_progress" && <Link className="text-xs text-primary underline underline-offset-2" to={`/student/assessments/attempt/${t.id}/result`}>View</Link>}
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
