import { useQuery } from "@tanstack/react-query";
import { Download, Eye, Loader2, ShieldAlert, ShieldCheck } from "lucide-react";
import * as React from "react";
import { toast } from "sonner";
import { ErrorState } from "@/components/app/States";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog";
import { Skeleton } from "@/components/ui/skeleton";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { fmtDateTime } from "@/features/lms/coursework/courseworkShared";
import { api, downloadFile, errorMessage } from "@/lib/api";
import { P } from "@/lib/permissions";
import { useAuth } from "@/stores/authStore";
import type { AssessmentDetail } from "./types";

interface Row {
  attemptId: string;
  studentName: string;
  enrollmentNo: string;
  attemptNo: number;
  status: string;
  submitReason?: string | null;
  startedAt: string;
  submittedAt?: string | null;
  score?: number | null;
  totalMarks: number;
  violationCount: number;
  eventCount: number;
  byKind: Record<string, number>;
}
interface Report {
  title: string;
  proctoring: Record<string, unknown>;
  summary: { attempts: number; flagged: number; terminated: number; totalViolations: number };
  rows: Row[];
}
interface TimelineEvent {
  id: string; kind: string; label: string; counted: boolean; violationNo?: number | null;
  at: string; secondsFromStart: number; detail: Record<string, unknown>;
}
interface Timeline { attempt: Row; events: TimelineEvent[] }

const STATUS: Record<string, string> = {
  in_progress: "In progress", submitted: "Submitted", auto_submitted: "Auto-submitted (time)",
  graded: "Graded", terminated: "Terminated",
};
// What a faculty member wants to scan for; everything else is in the timeline.
const CHIPS: [string, string][] = [
  ["tab_hidden", "tab switch"], ["window_blur", "window blur"], ["fullscreen_exit", "left full screen"],
  ["paste", "paste"], ["copy", "copy"], ["cut", "cut"], ["context_menu", "right-click"],
  ["session_takeover", "second tab"], ["connection_gap", "signal gap"],
];

const mmss = (s: number) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;

function Summary({ s }: { s: Report["summary"] }) {
  const items: [string, number][] = [
    ["Attempts", s.attempts], ["With warnings", s.flagged], ["Terminated", s.terminated], ["Total violations", s.totalViolations],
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

function TimelineDialog({ assessmentId, attemptId, onClose }: { assessmentId: string; attemptId: string | null; onClose: () => void }) {
  const can = useAuth((s) => s.can);
  const [exporting, setExporting] = React.useState(false);
  const q = useQuery({
    queryKey: ["assessments", assessmentId, "proctoring", attemptId],
    enabled: !!attemptId,
    queryFn: async () => (await api.get<Timeline>(`/assessments/${assessmentId}/attempts/${attemptId}/proctoring`)).data,
  });
  const download = async () => {
    setExporting(true);
    try { await saveCsv(`/assessments/${assessmentId}/proctoring/export`, { attemptId: attemptId ?? undefined }); }
    catch (e) { toast.error(errorMessage(e)); } finally { setExporting(false); }
  };
  const a = q.data?.attempt;
  return (
    <Dialog open={!!attemptId} onOpenChange={(o) => !o && onClose()}>
      <DialogContent wide>
        <DialogTitle>{a ? `${a.studentName} · attempt ${a.attemptNo}` : "Timeline"}</DialogTitle>
        <DialogDescription>
          Every event from the start of the attempt to its end, with the server's time. Events marked “counted” are the violations the server counted.
        </DialogDescription>
        {q.isLoading && <Skeleton className="h-40 w-full" />}
        {q.isError && <ErrorState error={q.error} onRetry={() => void q.refetch()} />}
        {a && q.data && (
          <>
            <div className="flex flex-wrap items-center gap-2 text-sm">
              <Badge variant={a.status === "terminated" ? "danger" : "neutral"}>{STATUS[a.status] ?? a.status}</Badge>
              <span>Started {fmtDateTime(a.startedAt)}</span>
              {a.submittedAt && <span>· Ended {fmtDateTime(a.submittedAt)}</span>}
              <span>· Violations <strong>{a.violationCount}</strong></span>
              <span>· Score {a.score ?? "—"} / {a.totalMarks}</span>
              {can(P.EXPORT_DATA) && (
                <Button className="ml-auto" size="sm" variant="outline" disabled={exporting} onClick={() => void download()}>
                  {exporting ? <Loader2 className="size-4 animate-spin" aria-hidden /> : <Download className="size-4" aria-hidden />} CSV
                </Button>
              )}
            </div>
            <div className="max-h-[50vh] overflow-y-auto rounded-md border border-border">
              <Table>
                <TableHeader>
                  <TableRow><TableHead>Time in</TableHead><TableHead>Clock</TableHead><TableHead>Event</TableHead><TableHead>Counted</TableHead></TableRow>
                </TableHeader>
                <TableBody>
                  {q.data.events.map((e) => (
                    <TableRow key={e.id} className={e.counted ? "bg-warning-subtle" : undefined}>
                      <TableCell className="tabular-nums">{mmss(e.secondsFromStart)}</TableCell>
                      <TableCell className="whitespace-nowrap text-xs text-muted-foreground">{new Date(e.at).toLocaleTimeString()}</TableCell>
                      <TableCell>
                        {e.label}
                        {e.kind === "attempt_ended" && typeof e.detail.reason === "string" && <span className="text-xs text-muted-foreground"> ({e.detail.reason.replace("_", " ")})</span>}
                        {e.kind === "connection_gap" && typeof e.detail.seconds === "number" && <span className="text-xs text-muted-foreground"> ({e.detail.seconds}s)</span>}
                      </TableCell>
                      <TableCell>{e.counted ? <Badge variant="warning">Violation {e.violationNo}</Badge> : <span className="text-xs text-muted-foreground">—</span>}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          </>
        )}
      </DialogContent>
    </Dialog>
  );
}

async function saveCsv(path: string, params?: Record<string, string | undefined>) {
  const { blob, filename, truncated } = await downloadFile(path, params);
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
  if (truncated) toast.warning("Only the first 20,000 events were exported.");
  else toast.success("Export downloaded");
}

export function ProctoringTab({ detail }: { detail: AssessmentDetail }) {
  const can = useAuth((s) => s.can);
  const [open, setOpen] = React.useState<string | null>(null);
  const [exporting, setExporting] = React.useState(false);
  const q = useQuery({
    queryKey: ["assessments", detail.id, "proctoring"],
    queryFn: async () => (await api.get<Report>(`/assessments/${detail.id}/proctoring`)).data,
    refetchInterval: detail.status === "published" ? 30_000 : false, // live while students are taking it
  });
  if (q.isLoading) return <Skeleton className="h-40 w-full" />;
  if (q.isError || !q.data) return <ErrorState error={q.error} onRetry={() => void q.refetch()} />;
  const r = q.data;
  const on = r.proctoring.enabled === true;

  return (
    <div className="space-y-4">
      {on ? (
        <p className="flex items-center gap-2 text-sm"><ShieldCheck className="size-4 text-success-text" aria-hidden />
          Proctoring is on · terminates after <strong>{String(r.proctoring.maxViolations ?? 3)}</strong> violations ·
          {r.proctoring.fullscreen === true && " full screen,"}{r.proctoring.detectTabSwitch === true && " tab switching,"}
          {r.proctoring.blockClipboard === true && " copy/paste,"}{r.proctoring.blockContextMenu === true && " right-click"}
        </p>
      ) : (
        <Alert>Proctoring is turned off for this assessment, so no events are recorded. Turn it on in Settings while the assessment is still a draft.</Alert>
      )}
      <Alert>
        Browser-only proctoring is a deterrent and an audit trail, not proof. It cannot see a second device, and a determined student can bypass a browser. Use the timeline as evidence to review, not as a verdict.
      </Alert>

      <Summary s={r.summary} />

      {can(P.EXPORT_DATA) && r.rows.length > 0 && (
        <div className="flex justify-end">
          <Button variant="outline" size="sm" disabled={exporting} onClick={() => {
            setExporting(true);
            saveCsv(`/assessments/${detail.id}/proctoring/export`).catch((e) => toast.error(errorMessage(e))).finally(() => setExporting(false));
          }}>
            {exporting ? <Loader2 className="size-4 animate-spin" aria-hidden /> : <Download className="size-4" aria-hidden />} Export CSV (all attempts)
          </Button>
        </div>
      )}

      {r.rows.length === 0 ? (
        <p className="rounded-lg border border-dashed border-border p-8 text-center text-sm text-muted-foreground">
          No student has started this assessment yet.
        </p>
      ) : (
        <div className="rounded-lg border border-border bg-card">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Student</TableHead><TableHead>Attempt</TableHead><TableHead>Status</TableHead>
                <TableHead>Violations</TableHead><TableHead>What happened</TableHead><TableHead>Score</TableHead><TableHead><span className="sr-only">Timeline</span></TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {r.rows.map((x) => (
                <TableRow key={x.attemptId}>
                  <TableCell>
                    <p className="font-medium">{x.studentName}</p>
                    <p className="text-xs text-muted-foreground">{x.enrollmentNo}</p>
                  </TableCell>
                  <TableCell className="tabular-nums">#{x.attemptNo}<p className="text-xs text-muted-foreground">{fmtDateTime(x.startedAt)}</p></TableCell>
                  <TableCell><Badge variant={x.status === "terminated" ? "danger" : x.status === "in_progress" ? "warning" : "neutral"}>{STATUS[x.status] ?? x.status}</Badge></TableCell>
                  <TableCell>
                    {x.violationCount > 0
                      ? <Badge variant="warning"><ShieldAlert className="size-3" aria-hidden /> {x.violationCount}</Badge>
                      : <span className="text-muted-foreground">0</span>}
                  </TableCell>
                  <TableCell className="max-w-xs">
                    <span className="flex flex-wrap gap-1">
                      {CHIPS.filter(([k]) => x.byKind[k]).map(([k, label]) => <Badge key={k} variant="outline">{x.byKind[k]}× {label}</Badge>)}
                      {!CHIPS.some(([k]) => x.byKind[k]) && <span className="text-xs text-muted-foreground">Nothing flagged</span>}
                    </span>
                  </TableCell>
                  <TableCell className="tabular-nums">{x.score ?? "—"} / {x.totalMarks}</TableCell>
                  <TableCell><Button size="sm" variant="outline" onClick={() => setOpen(x.attemptId)}><Eye className="size-4" aria-hidden /> Timeline</Button></TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
      <TimelineDialog assessmentId={detail.id} attemptId={open} onClose={() => setOpen(null)} />
    </div>
  );
}
