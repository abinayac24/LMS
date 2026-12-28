import { useQuery } from "@tanstack/react-query";
import { CheckCircle2, Hourglass, Lock, XCircle } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import { Breadcrumbs } from "@/components/app/Common";
import { ErrorState } from "@/components/app/States";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { MarkdownView } from "@/features/lms/builder/MarkdownView";
import { fmtDateTime } from "@/features/lms/coursework/courseworkShared";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";
import { type AnswerValue, type AttemptResult, type ReviewQuestion } from "./studentTypes";

const textOf = (q: ReviewQuestion, v: AnswerValue): string => {
  if (q.options.length) {
    const picked = (v.choice ?? []).map((p) => q.options.find((o) => o.position === p)?.text).filter(Boolean);
    return picked.length ? picked.join(", ") : "Not answered";
  }
  if (v.blanks) return v.blanks.filter((b) => b.trim()).join(" | ") || "Not answered";
  return v.text?.trim() ? v.text : "Not answered";
};

function correctText(q: ReviewQuestion): string | null {
  const c = q.correctAnswer;
  if (c.correct) return c.correct.map((p) => q.options.find((o) => o.position === p)?.text).filter(Boolean).join(", ");
  if (c.answers) return c.answers.map((g) => g.join(" / ")).join(" | ");
  return null;
}

function ReviewItem({ q, n }: { q: ReviewQuestion; n: number }) {
  const correct = correctText(q);
  return (
    <li className="space-y-2 rounded-lg border border-border bg-card p-4">
      <div className="flex flex-wrap items-center gap-2 text-xs">
        <Badge variant="outline">Q{n}</Badge>
        {q.pendingManual ? <Badge variant="info"><Hourglass className="size-3" aria-hidden /> Awaiting grading</Badge>
          : q.isCorrect ? <Badge variant="success"><CheckCircle2 className="size-3" aria-hidden /> Correct</Badge>
          : <Badge variant="danger"><XCircle className="size-3" aria-hidden /> {q.marks > 0 ? "Partly correct" : "Incorrect"}</Badge>}
        <span className="text-muted-foreground">{q.marks} / {q.maxMarks} marks</span>
      </div>
      {q.passage && <div className="rounded-md bg-muted/50 p-2"><MarkdownView source={q.passage} /></div>}
      <MarkdownView source={q.stem} />
      <dl className="space-y-1 text-sm">
        <div className="flex gap-2"><dt className="w-28 shrink-0 text-muted-foreground">Your answer</dt><dd className="min-w-0 whitespace-pre-wrap break-words">{textOf(q, q.yourAnswer)}</dd></div>
        {correct && <div className="flex gap-2"><dt className="w-28 shrink-0 text-muted-foreground">Correct answer</dt><dd className="font-medium text-success-text">{correct}</dd></div>}
      </dl>
      {q.explanation && <div className="rounded-md border border-border bg-secondary/40 p-3 text-sm"><p className="mb-1 text-xs font-semibold text-muted-foreground">Explanation</p><MarkdownView source={q.explanation} /></div>}
    </li>
  );
}

export function AttemptResultPage() {
  const { attemptId = "" } = useParams();
  const q = useQuery({
    queryKey: ["/learn/attempts", attemptId, "result"],
    queryFn: async () => (await api.get<AttemptResult>(`/learn/attempts/${attemptId}/result`)).data,
  });
  if (q.isLoading) return <div className="space-y-3"><Skeleton className="h-8 w-64" /><Skeleton className="h-40 w-full" /></div>;
  if (q.isError || !q.data) return <ErrorState error={q.error} onRetry={() => void q.refetch()} />;
  const r = q.data;
  const reason = r.submitReason === "time_up" ? "Submitted automatically when time ran out." : r.submitReason === "violations" ? `This attempt was ended automatically because the proctoring warning limit was reached. The answers you had saved were graded.` : null;

  return (
    <div className="mx-auto max-w-3xl space-y-5">
      <Breadcrumbs items={[{ label: "Assessments", to: "/student/assessments" }, { label: r.title, to: `/student/assessments/${r.assessmentId}` }, { label: `Attempt ${r.attemptNo}` }]} />
      <section className="rounded-lg border border-border bg-card p-6 text-center shadow-sm">
        <p className="text-sm text-muted-foreground">{r.title} · Attempt {r.attemptNo}</p>
        <p className="mt-2 text-5xl font-semibold tabular-nums">
          {r.score ?? "—"}<span className="text-2xl text-muted-foreground"> / {r.totalMarks}</span>
        </p>
        {r.percent != null && <p className="mt-1 text-lg">{r.percent}%</p>}
        {r.passed != null && (
          <Badge className="mt-3" variant={r.passed ? "success" : "danger"}>
            {r.passed ? "Passed" : "Not passed"}{r.passPercent != null && ` (pass mark ${r.passPercent}%)`}
          </Badge>
        )}
        {r.submittedAt && <p className="mt-3 text-xs text-muted-foreground">Submitted {fmtDateTime(r.submittedAt)}</p>}
      </section>

      {reason && <Alert>{reason}</Alert>}
      {r.pendingManual > 0 && (
        <Alert>
          {r.pendingManual} answer{r.pendingManual === 1 ? " is" : "s are"} waiting for your instructor to grade. Your score so far is shown and will change when grading is done.
        </Alert>
      )}

      {r.sections.length > 1 && (
        <section className="space-y-2">
          <h2 className="text-sm font-semibold">Section scores</h2>
          <ul className="divide-y divide-border rounded-lg border border-border bg-card">
            {r.sections.map((s) => (
              <li key={s.title} className="flex items-center justify-between px-4 py-2.5 text-sm">
                <span>{s.title}</span><span className="tabular-nums">{s.score} / {s.maxMarks}</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      {r.review ? (
        <section className="space-y-3">
          <h2 className="text-sm font-semibold">Review your answers</h2>
          <ol className="space-y-3">{r.review.map((x, i) => <ReviewItem key={x.questionId} q={x} n={i + 1} />)}</ol>
        </section>
      ) : (
        <div className={cn("flex items-start gap-3 rounded-lg border border-dashed border-border bg-card p-4 text-sm text-muted-foreground")}>
          <Lock className="mt-0.5 size-4 shrink-0" aria-hidden />
          <p>
            {r.reviewPolicy === "after_deadline"
              ? `Correct answers and explanations will be available after the assessment closes${r.reviewOpensAt ? ` (${fmtDateTime(r.reviewOpensAt)})` : ""}.`
              : "Your instructor has chosen not to show the questions and correct answers for this assessment."}
          </p>
        </div>
      )}

      <Button asChild variant="outline"><Link to={`/student/assessments/${r.assessmentId}`}>Back to assessment</Link></Button>
    </div>
  );
}
