import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, CheckCircle2, Download, FileText, Loader2, Paperclip, Upload, X } from "lucide-react";
import * as React from "react";
import { Link, useParams } from "react-router-dom";
import { toast } from "sonner";
import { ErrorState } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Label, Textarea } from "@/components/ui/form-controls";
import { Skeleton } from "@/components/ui/skeleton";
import type { LearnAssignmentItem } from "@/features/learning/StudentAssignmentsPage";
import { formatBytes } from "@/features/lms/builder/builderTypes";
import { MarkdownView } from "@/features/lms/builder/MarkdownView";
import {
  fmtDateTime, openFile, SubmissionBadge, timeLeft, type Attempt, type Criterion, type FileRef,
} from "@/features/lms/coursework/courseworkShared";
import { api, ApiError, errorMessage, putBinary } from "@/lib/api";
import { cn } from "@/lib/utils";

interface Detail extends LearnAssignmentItem {
  instructions: string;
  allowText: boolean;
  allowFile: boolean;
  allowLate: boolean;
  allowResubmission: boolean;
  maxFiles: number;
  maxFileMb: number;
  allowedExtensions?: string[] | null;
  resources: FileRef[];
  rubric: Criterion[];
  attemptsList: Attempt[];
  canSubmit: boolean;
  cannotSubmitReason?: string | null;
  feedback?: string | null;
  evaluatedAt?: string | null;
}

const newToken = () => (globalThis.crypto?.randomUUID?.() ?? `${Date.now()}-${Math.random().toString(36).slice(2)}`).slice(0, 64);

function FileLine({ f }: { f: FileRef }) {
  return (
    <li className="flex items-center gap-2 text-sm">
      <FileText className="size-4 shrink-0 text-muted-foreground" aria-hidden />
      <span className="min-w-0 flex-1 truncate">{f.filename}</span>
      <span className="shrink-0 text-xs text-muted-foreground">{formatBytes(f.sizeBytes)}</span>
      <Button size="sm" variant="ghost" aria-label={`Download ${f.filename}`} onClick={() => openFile(`/learn/files/${f.id}/access`).catch((e) => toast.error(errorMessage(e)))}>
        <Download />
      </Button>
    </li>
  );
}

function Panel({ title, children, className }: { title: string; children: React.ReactNode; className?: string }) {
  return (
    <section aria-label={title} className={cn("space-y-3 rounded-lg border border-border bg-card p-4 shadow-sm", className)}>
      <h2 className="text-sm font-semibold">{title}</h2>
      {children}
    </section>
  );
}

function Fact({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex items-baseline justify-between gap-3 text-sm">
      <dt className="text-muted-foreground">{label}</dt>
      <dd className="text-right font-medium">{children}</dd>
    </div>
  );
}

/** Marks and rubric scores of a returned result (also used inside the history). */
function Scores({ attempt, max }: { attempt: Attempt; max: number }) {
  if (attempt.scores.length === 0) return null;
  return (
    <ul className="space-y-1 text-sm">
      {attempt.scores.map((s) => (
        <li key={s.criterionId} className="flex items-baseline justify-between gap-3 border-b border-border/60 py-1 last:border-0">
          <span>{s.title}{s.comment && <span className="block text-xs text-muted-foreground">{s.comment}</span>}</span>
          <span className="shrink-0 tabular-nums">{s.marks} / {s.maxMarks}</span>
        </li>
      ))}
      <li className="flex justify-between pt-1 font-semibold"><span>Total</span><span className="tabular-nums">{attempt.marks} / {max}</span></li>
    </ul>
  );
}

export function StudentAssignmentPage() {
  const { assignmentId = "" } = useParams();
  const qc = useQueryClient();
  const key = ["/learn/coursework", assignmentId];
  const q = useQuery({ queryKey: key, queryFn: async () => (await api.get<Detail>(`/learn/coursework/${assignmentId}`)).data });
  const [text, setText] = React.useState("");
  const [files, setFiles] = React.useState<FileRef[]>([]);
  const [uploading, setUploading] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);
  const [confirmed, setConfirmed] = React.useState<string | null>(null);
  const input = React.useRef<HTMLInputElement>(null);
  const token = React.useRef(newToken()); // one token per form: a double click cannot create two attempts
  const sending = React.useRef(false);
  const d = q.data;

  const validate = (file: File): string | null => {
    if (!d) return null;
    const ext = file.name.split(".").pop()?.toLowerCase() ?? "";
    if (d.allowedExtensions?.length && !d.allowedExtensions.includes(ext))
      return `This assignment accepts only: ${d.allowedExtensions.map((e) => "." + e).join(", ")}.`;
    if (file.size > d.maxFileMb * 1024 * 1024) return `“${file.name}” is larger than ${d.maxFileMb} MB.`;
    if (file.size === 0) return `“${file.name}” is empty.`;
    if (files.length >= d.maxFiles) return `You can attach at most ${d.maxFiles} files.`;
    return null;
  };

  const upload = async (file: File) => {
    setError(null);
    const problem = validate(file);
    if (problem) return setError(problem);
    setUploading(true);
    try {
      const { data } = await putBinary<{ file: FileRef }>(`/learn/coursework/${assignmentId}/files?filename=${encodeURIComponent(file.name)}`, file);
      setFiles((f) => [...f, data.file]);
    } catch (e) {
      setError(e instanceof ApiError && e.status === 413 ? `“${file.name}” is too large.` : errorMessage(e));
    } finally {
      setUploading(false);
      if (input.current) input.current.value = "";
    }
  };

  const removeFile = (f: FileRef) => {
    setFiles((list) => list.filter((x) => x.id !== f.id));
    void api.del(`/learn/coursework/${assignmentId}/files/${f.id}`).catch(() => undefined); // best effort; cleaned up server-side anyway
  };

  const submit = useMutation({
    mutationFn: async () =>
      (await api.post<Detail>(`/learn/coursework/${assignmentId}/submit`, { textResponse: text.trim() || null, fileIds: files.map((f) => f.id), clientToken: token.current })).data,
    onSuccess: (data) => {
      const last = data.attemptsList[data.attemptsList.length - 1];
      setConfirmed(last ? `Submission received on ${fmtDateTime(last.submittedAt)} (attempt ${last.attemptNo}).` : "Submission received.");
      setText(""); setFiles([]); setError(null);
      token.current = newToken();
      qc.setQueryData(key, data);
      qc.invalidateQueries({ queryKey: ["/learn/coursework"] });
    },
    onError: (e) => { setError(errorMessage(e)); void q.refetch(); },
    onSettled: () => { sending.current = false; },
  });
  const send = () => {
    if (sending.current || submit.isPending) return; // ignore repeated clicks
    sending.current = true;
    setConfirmed(null);
    submit.mutate();
  };

  const back = (
    <Link to="/student/assignments" className="inline-flex items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground">
      <ArrowLeft className="size-4" aria-hidden /> All assignments
    </Link>
  );
  if (q.isError) {
    const gone = q.error instanceof ApiError && q.error.status === 404;
    return (
      <div className="space-y-4">
        {back}
        {gone ? <ErrorState error={new Error("This assignment is not available. It may have been archived or you may no longer be enrolled.")} /> : <ErrorState error={q.error} onRetry={() => q.refetch()} />}
      </div>
    );
  }
  if (!d) return <div className="space-y-4" aria-busy>{back}<Skeleton className="h-24 w-full" /><Skeleton className="h-96 w-full" /></div>;

  const latest = d.attemptsList[d.attemptsList.length - 1];
  const left = d.status === "not_started" || d.status === "overdue" ? timeLeft(d.dueAt) : null;
  const nothingToSend = !text.trim() && files.length === 0;
  const types = [d.allowText && "text answer", d.allowFile && "file upload"].filter(Boolean).join(" and ");

  return (
    <div className="space-y-4">
      {back}
      <header className="flex flex-wrap items-start justify-between gap-3 rounded-lg border border-border bg-card px-5 py-4 shadow-sm">
        <div className="min-w-0 space-y-1">
          <h1 className="text-xl font-semibold tracking-tight sm:text-2xl">{d.title}</h1>
          <p className="text-sm text-muted-foreground">{d.courseTitle}</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {d.isLate && <Badge variant="warning">Late</Badge>}
          <SubmissionBadge status={d.status} />
        </div>
      </header>

      <div className="grid items-start gap-4 lg:grid-cols-[minmax(0,1fr)_21rem]">
        <div className="space-y-4">
          {d.status === "evaluated" && latest && (
            <section aria-label="Result" className="space-y-3 rounded-lg border border-success/30 bg-success-subtle p-4">
              <div className="flex flex-wrap items-baseline justify-between gap-2">
                <h2 className="flex items-center gap-2 text-sm font-semibold text-success-text"><CheckCircle2 className="size-4" aria-hidden /> Your result</h2>
                {d.evaluatedAt && <span className="text-xs text-muted-foreground">Evaluated {fmtDateTime(d.evaluatedAt)}</span>}
              </div>
              <p className="text-3xl font-semibold tabular-nums text-success-text">{d.marks} <span className="text-base font-normal">/ {d.maxMarks}</span></p>
              <Scores attempt={latest} max={d.maxMarks} />
              {d.feedback ? <p className="whitespace-pre-wrap text-sm"><span className="font-medium">Faculty feedback: </span>{d.feedback}</p> : <p className="text-sm text-muted-foreground">No written feedback.</p>}
            </section>
          )}
          {d.status === "under_review" && (
            <p className="rounded-lg border border-border bg-warning-subtle px-4 py-3 text-sm text-warning-text">Your faculty is reviewing your submission. Marks appear here once the result is returned.</p>
          )}
          {confirmed && (
            <p role="status" className="flex items-center gap-2 rounded-lg border border-success/30 bg-success-subtle px-4 py-3 text-sm text-success-text">
              <CheckCircle2 className="size-4 shrink-0" aria-hidden /> {confirmed}
            </p>
          )}

          <Panel title="Instructions">
            <MarkdownView source={d.instructions} />
          </Panel>

          <Panel title={latest ? "Resubmit" : "Your submission"}>
            {!d.canSubmit ? (
              <p className="text-sm text-muted-foreground">{d.cannotSubmitReason}</p>
            ) : (
              <>
                {d.dueAt && left?.overdue && <p className="rounded-md bg-warning-subtle px-3 py-2 text-sm text-warning-text">The deadline has passed. Your submission will be marked late.</p>}
                {latest && <p className="text-sm text-muted-foreground">Submitting again creates attempt {latest.attemptNo + 1}. Your earlier attempts stay in the history.</p>}
                {d.allowText && (
                  <div className="space-y-1.5">
                    <Label htmlFor="answer">Your answer</Label>
                    <Textarea id="answer" rows={7} value={text} maxLength={20000} onChange={(e) => setText(e.target.value)} placeholder="Type your answer here…" />
                    <p className="text-right text-xs text-muted-foreground tabular-nums">{text.length.toLocaleString()} / 20,000</p>
                  </div>
                )}
                {d.allowFile && (
                  <div className="space-y-2">
                    <p className="text-sm font-medium">Files <span className="font-normal text-muted-foreground">({files.length} / {d.maxFiles})</span></p>
                    {files.length > 0 && (
                      <ul className="space-y-1">
                        {files.map((f) => (
                          <li key={f.id} className="flex items-center gap-2 rounded-md border border-border px-2.5 py-1.5 text-sm">
                            <Paperclip className="size-4 text-muted-foreground" aria-hidden />
                            <span className="min-w-0 flex-1 truncate">{f.filename}</span>
                            <span className="text-xs text-muted-foreground">{formatBytes(f.sizeBytes)}</span>
                            <Button type="button" size="icon" variant="ghost" aria-label={`Remove ${f.filename}`} onClick={() => removeFile(f)}><X /></Button>
                          </li>
                        ))}
                      </ul>
                    )}
                    <input
                      ref={input} type="file" className="sr-only" id="file-pick" disabled={uploading || files.length >= d.maxFiles}
                      accept={(d.allowedExtensions?.length ? d.allowedExtensions : ["pdf", "doc", "docx", "ppt", "pptx", "xls", "xlsx", "txt", "csv", "png", "jpg", "jpeg", "webp"]).map((e) => "." + e).join(",")}
                      onChange={(e) => e.target.files?.[0] && void upload(e.target.files[0])}
                    />
                    <Button type="button" variant="outline" size="sm" disabled={uploading || files.length >= d.maxFiles} onClick={() => input.current?.click()}>
                      {uploading ? <Loader2 className="animate-spin" /> : <Upload />} {uploading ? "Uploading…" : "Add a file"}
                    </Button>
                  </div>
                )}
                {error && <p role="alert" className="rounded-md bg-danger-subtle px-3 py-2 text-sm text-danger-text">{error}</p>}
                <Button onClick={send} loading={submit.isPending} disabled={nothingToSend || uploading}>Submit</Button>
              </>
            )}
          </Panel>

          {d.attemptsList.length > 0 && (
            <Panel title={`Submission history (${d.attemptsList.length})`}>
              <div className="space-y-3">
                {[...d.attemptsList].reverse().map((a) => (
                  <article key={a.id} className="space-y-2 rounded-md border border-border p-3">
                    <div className="flex flex-wrap items-center gap-2 text-sm">
                      <span className="font-semibold">Attempt {a.attemptNo}</span>
                      <SubmissionBadge status={a.status} />
                      {a.isLate && <Badge variant="warning">Late</Badge>}
                      <span className="text-xs text-muted-foreground">{fmtDateTime(a.submittedAt)}</span>
                    </div>
                    {a.textResponse && <p className="max-h-60 overflow-y-auto whitespace-pre-wrap break-words rounded-md bg-muted/50 p-3 text-sm">{a.textResponse}</p>}
                    {a.files.length > 0 && <ul className="space-y-1.5">{a.files.map((f) => <FileLine key={f.id} f={f} />)}</ul>}
                    {a.status === "evaluated" && a.marks != null && <p className="text-sm"><span className="font-medium">Marks:</span> {a.marks} / {d.maxMarks}</p>}
                  </article>
                ))}
              </div>
            </Panel>
          )}
        </div>

        <aside className="space-y-4 lg:sticky lg:top-4">
          <Panel title="Details">
            <dl className="space-y-2">
              <Fact label="Deadline">{d.dueAt ? fmtDateTime(d.dueAt) : "None"}</Fact>
              {left && <Fact label="Time"><span className={left.overdue ? "text-danger-text" : ""}>{left.text}</span></Fact>}
              <Fact label="Maximum marks">{d.maxMarks}</Fact>
              <Fact label="Attempts">{d.attempts}</Fact>
              {d.lastSubmittedAt && <Fact label="Last submitted">{fmtDateTime(d.lastSubmittedAt)}</Fact>}
              <Fact label="Late submissions">{d.allowLate ? "Accepted" : "Not accepted"}</Fact>
              <Fact label="Resubmission">{d.allowResubmission ? "Allowed" : "Not allowed"}</Fact>
            </dl>
          </Panel>
          <Panel title="Submission requirements">
            <ul className="list-disc space-y-1 pl-4 text-sm text-muted-foreground">
              <li>Accepts a {types}.</li>
              {d.allowFile && (
                <>
                  <li>Up to {d.maxFiles} files, {d.maxFileMb} MB each.</li>
                  <li>{d.allowedExtensions?.length ? `Types: ${d.allowedExtensions.map((e) => "." + e).join(", ")}.` : "Documents, spreadsheets, presentations and images."}</li>
                </>
              )}
            </ul>
          </Panel>
          {d.rubric.length > 0 && (
            <Panel title="How it will be graded">
              <ul className="space-y-2 text-sm">
                {d.rubric.map((c) => (
                  <li key={c.id} className="flex items-baseline justify-between gap-3">
                    <span>{c.title}{c.description && <span className="block text-xs text-muted-foreground">{c.description}</span>}</span>
                    <span className="shrink-0 tabular-nums text-muted-foreground">{c.maxMarks}</span>
                  </li>
                ))}
              </ul>
            </Panel>
          )}
          {d.resources.length > 0 && (
            <Panel title="Reference materials">
              <ul className="space-y-1.5">{d.resources.map((f) => <FileLine key={f.id} f={f} />)}</ul>
            </Panel>
          )}
        </aside>
      </div>
    </div>
  );
}
