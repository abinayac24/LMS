import { useQuery } from "@tanstack/react-query";
import { ChevronDown, ChevronRight, Download, Loader2 } from "lucide-react";
import * as React from "react";
import { toast } from "sonner";
import { ErrorState } from "@/components/app/States";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { api, downloadFile, errorMessage } from "@/lib/api";
import { P } from "@/lib/permissions";
import { useAuth } from "@/stores/authStore";
import type { AssessmentDetail } from "./types";
import { typeLabel } from "./types";

interface OptionStat { position: number; text: string; correct: boolean; picked: number; pickedPercent: number; pickedByTop: number; pickedByBottom: number; unused: boolean }
interface QuestionStat {
  questionId: string; section: string; qtype: string; stem: string; marks: number; attempts: number; answeredPercent: number;
  correctPercent?: number | null; difficulty?: number | null; discrimination?: number | null; averageMarks: number; flags: string[]; options: OptionStat[];
}
interface Analytics {
  attempts: number; passPercent?: number | null; passRate?: number | null;
  scores: { mean?: number | null; median?: number | null; stdev?: number | null; min?: number | null; max?: number | null };
  distribution: { from: number; to: number; count: number }[];
  enoughForDiscrimination: boolean; minForDiscrimination: number; questions: QuestionStat[];
}

const FLAG: Record<string, { text: string; variant: "warning" | "danger" | "info" }> = {
  too_easy: { text: "Too easy", variant: "info" },
  too_hard: { text: "Too hard", variant: "warning" },
  weak_discrimination: { text: "Weak discrimination", variant: "warning" },
  negative_discrimination: { text: "Strong students did worse", variant: "danger" },
  often_skipped: { text: "Often skipped", variant: "warning" },
};

const pct = (v?: number | null) => (v == null ? "—" : `${v}%`);
const level = (p?: number | null) => (p == null ? "—" : p >= 0.8 ? "Easy" : p >= 0.4 ? "Medium" : "Hard");

function Tiles({ a }: { a: Analytics }) {
  const items: [string, string][] = [
    ["Attempts analysed", String(a.attempts)], ["Average score", pct(a.scores.mean)], ["Median", pct(a.scores.median)],
    ["Pass rate", pct(a.passRate)], ["Highest", pct(a.scores.max)], ["Lowest", pct(a.scores.min)],
  ];
  return (
    <dl className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
      {items.map(([k, v]) => (
        <div key={k} className="rounded-lg border border-border bg-card p-3">
          <dt className="text-xs text-muted-foreground">{k}</dt>
          <dd className="text-2xl font-semibold tabular-nums">{v}</dd>
        </div>
      ))}
    </dl>
  );
}

function Distribution({ a }: { a: Analytics }) {
  const max = Math.max(1, ...a.distribution.map((b) => b.count));
  return (
    <section aria-labelledby="dist-h" className="rounded-lg border border-border bg-card p-4">
      <h3 id="dist-h" className="mb-3 text-sm font-semibold">Score distribution</h3>
      <div className="flex h-36 items-end gap-1.5" role="img" aria-label={`Score distribution: ${a.distribution.map((b) => `${b.from} to ${b.to} percent, ${b.count}`).join("; ")}`}>
        {a.distribution.map((b) => (
          <div key={b.from} className="flex h-full flex-1 flex-col items-center justify-end gap-1">
            <span className="text-xs tabular-nums text-muted-foreground">{b.count}</span>
            <div className="w-full rounded-t bg-primary/80" style={{ height: `${(b.count / max) * 100}%`, minHeight: b.count ? 4 : 0 }} />
            <span className="text-[10px] text-muted-foreground">{b.from}</span>
          </div>
        ))}
      </div>
      <p className="mt-2 text-xs text-muted-foreground">Students per score band (percent). Pass mark: {a.passPercent != null ? `${a.passPercent}%` : "not set"}.</p>
    </section>
  );
}

function Options({ q }: { q: QuestionStat }) {
  return (
    <table className="w-full text-xs">
      <caption className="sr-only">How often each option was chosen</caption>
      <thead>
        <tr className="text-left text-muted-foreground">
          <th scope="col" className="py-1 pr-2 font-medium">Option</th><th scope="col" className="px-2 font-medium">Chosen</th>
          <th scope="col" className="px-2 font-medium">Top 27%</th><th scope="col" className="px-2 font-medium">Bottom 27%</th><th scope="col" className="px-2 font-medium">Note</th>
        </tr>
      </thead>
      <tbody>
        {q.options.map((o) => (
          <tr key={o.position} className="border-t border-border">
            <td className="py-1 pr-2">{o.text}{o.correct && <Badge variant="success" className="ml-2">Correct</Badge>}</td>
            <td className="px-2 tabular-nums">{o.picked} ({o.pickedPercent}%)</td>
            <td className="px-2 tabular-nums">{o.pickedByTop}</td><td className="px-2 tabular-nums">{o.pickedByBottom}</td>
            <td className="px-2 text-muted-foreground">{o.unused ? "Nobody chose this — a weak distractor" : !o.correct && o.pickedByTop > o.pickedByBottom ? "Strong students chose this" : ""}</td>
          </tr>
        ))}
      </tbody>
    </table>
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

export function AnalyticsTab({ detail }: { detail: AssessmentDetail }) {
  const can = useAuth((s) => s.can);
  const [open, setOpen] = React.useState<string | null>(null);
  const [exporting, setExporting] = React.useState(false);
  const q = useQuery({
    queryKey: ["assessments", detail.id, "analytics"],
    queryFn: async () => (await api.get<Analytics>(`/assessments/${detail.id}/analytics`)).data,
  });
  if (q.isPending) return <Skeleton className="h-64 w-full" />;
  if (q.isError) return <ErrorState error={q.error} onRetry={() => q.refetch()} />;
  const a = q.data;
  if (a.attempts === 0) {
    return <p className="rounded-lg border border-dashed border-border p-8 text-center text-sm text-muted-foreground">No finished attempts to analyse yet. Attempts that are still waiting for manual grading are included once graded.</p>;
  }
  return (
    <div className="space-y-4">
      <Tiles a={a} />
      <Distribution a={a} />
      {!a.enoughForDiscrimination && (
        <Alert variant="info">
          Only {a.attempts} attempt{a.attempts === 1 ? "" : "s"} so far. Difficulty is shown, but discrimination and the quality flags need at least {a.minForDiscrimination} attempts to be meaningful.
        </Alert>
      )}
      <div className="flex items-center justify-between gap-2">
        <h3 className="text-sm font-semibold">Item analysis</h3>
        {can(P.EXPORT_DATA) && (
          <Button size="sm" variant="outline" disabled={exporting} onClick={() => {
            setExporting(true);
            saveCsv(`/assessments/${detail.id}/analytics/export`).catch((e) => toast.error(errorMessage(e))).finally(() => setExporting(false));
          }}>
            {exporting ? <Loader2 className="size-4 animate-spin" aria-hidden /> : <Download className="size-4" aria-hidden />} Export CSV
          </Button>
        )}
      </div>
      <div className="overflow-x-auto rounded-lg border border-border bg-card">
        <table className="w-full text-sm">
          <caption className="sr-only">Per-question difficulty and discrimination</caption>
          <thead className="bg-muted/50 text-left text-xs text-muted-foreground">
            <tr>
              <th scope="col" className="p-2 font-medium"><span className="sr-only">Details</span></th>
              <th scope="col" className="p-2 font-medium">Question</th><th scope="col" className="p-2 font-medium">Type</th>
              <th scope="col" className="p-2 font-medium">Attempts</th><th scope="col" className="p-2 font-medium">Correct</th>
              <th scope="col" className="p-2 font-medium" title="Average share of the marks students earned">Difficulty</th>
              <th scope="col" className="p-2 font-medium" title="Top 27% minus bottom 27%">Discrimination</th>
              <th scope="col" className="p-2 font-medium">Flags</th>
            </tr>
          </thead>
          <tbody>
            {a.questions.map((s) => {
              const expandable = s.options.length > 0;
              const isOpen = open === s.questionId;
              return (
                <React.Fragment key={s.questionId}>
                  <tr className="border-t border-border align-top">
                    <td className="p-2">
                      {expandable && (
                        <button type="button" className="rounded p-0.5 hover:bg-muted focus-visible:outline focus-visible:outline-2" aria-expanded={isOpen} aria-label={`${isOpen ? "Hide" : "Show"} option breakdown`} onClick={() => setOpen(isOpen ? null : s.questionId)}>
                          {isOpen ? <ChevronDown className="size-4" aria-hidden /> : <ChevronRight className="size-4" aria-hidden />}
                        </button>
                      )}
                    </td>
                    <td className="max-w-md p-2"><span className="line-clamp-2">{s.stem}</span><span className="text-xs text-muted-foreground">{s.section} · {s.marks} mark{s.marks === 1 ? "" : "s"}</span></td>
                    <td className="p-2 whitespace-nowrap">{typeLabel(s.qtype)}</td>
                    <td className="p-2 tabular-nums">{s.attempts}</td>
                    <td className="p-2 tabular-nums">{pct(s.correctPercent)}</td>
                    <td className="p-2 whitespace-nowrap tabular-nums">{s.difficulty ?? "—"} <span className="text-xs text-muted-foreground">{level(s.difficulty)}</span></td>
                    <td className="p-2 tabular-nums">{s.discrimination ?? "—"}</td>
                    <td className="p-2"><div className="flex flex-wrap gap-1">{s.flags.map((f) => <Badge key={f} variant={FLAG[f]?.variant ?? "neutral"}>{FLAG[f]?.text ?? f}</Badge>)}</div></td>
                  </tr>
                  {isOpen && <tr className="bg-muted/30"><td /><td colSpan={7} className="p-3"><Options q={s} /></td></tr>}
                </React.Fragment>
              );
            })}
          </tbody>
        </table>
      </div>
      <p className="text-xs text-muted-foreground">Difficulty is the average share of marks earned (1.0 = everyone got full marks). Discrimination compares the top and bottom 27% of students by total score: near 0 or negative means the question does not separate strong from weak students.</p>
    </div>
  );
}
