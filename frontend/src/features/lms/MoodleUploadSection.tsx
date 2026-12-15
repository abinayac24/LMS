import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, CheckCircle2, CircleDashed, Info, Loader2, Upload, XCircle } from "lucide-react";
import * as React from "react";
import { Link } from "react-router-dom";
import { ErrorState } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input, Label } from "@/components/ui/form-controls";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiError, api, errorMessage, postBinary } from "@/lib/api";
import { formatSize } from "./DatasetCatalogPanel";
import {
  WORKFLOW, checkFile, moodleAvailability, platformVerdict, pollInterval, submissionLabel, submissionProgress, submissionStages, uploadState,
  type StageState, type SubmissionView, type UploadPolicyView,
} from "./moodleUpload";

const RIGHTS_FIELDS: [string, string][] = [
  ["rightsHolder", "Rights holder"], ["licence", "Licence"], ["grantReference", "Permission reference"],
];

const NOT_READY = "MOODLE_SUBMISSIONS_NOT_READY";
const STAGE_ICON: Record<StageState, React.ReactNode> = {
  done: <CheckCircle2 className="size-4 text-success" aria-hidden />,
  active: <Loader2 className="size-4 animate-spin text-info" aria-hidden />,
  waiting: <CircleDashed className="size-4 text-muted-foreground" aria-hidden />,
  failed: <XCircle className="size-4 text-danger" aria-hidden />,
};

/** The two queries behind the section, shared (same keys) with the panel header so the status is read once. */
export function useMoodleStatus() {
  const policy = useQuery({
    queryKey: ["moodle-submissions", "policy"],
    queryFn: async () => (await api.get<UploadPolicyView>("/moodle-submissions/policy")).data,
    retry: false,
  });
  const list = useQuery({
    queryKey: ["moodle-submissions", "list"],
    queryFn: async () => (await api.get<SubmissionView[]>("/moodle-submissions")).data,
    refetchInterval: (query) => pollInterval(query.state.data),
    enabled: !!policy.data,
    retry: false,
  });
  const code = (e: unknown) => (e instanceof ApiError ? e.code : null);
  const listNotReady = code(list.error) === NOT_READY;
  const availability = moodleAvailability({
    policy: policy.data, policyFailed: !!policy.error, policyErrorCode: code(policy.error), listNotReady,
  });
  return { policy, list, availability, listNotReady };
}

/**
 * Moodle backups inside Dataset Setup: how it works, whether it is available in THIS environment, the upload form and
 * this institution's own submissions. Everything shown is read from the API; the screen is always rendered, and the
 * server's availability (closed gate, missing migration, role) is only explained, never hidden. A submission ends at
 * "Waiting for platform review": nothing is imported or published from the upload itself.
 */
export function MoodleUploadSection() {
  const qc = useQueryClient();
  const { policy, list, availability, listNotReady } = useMoodleStatus();
  const state = uploadState(policy.data);
  const canSend = state.enabled && !listNotReady;
  const [file, setFile] = React.useState<File | null>(null);
  const [inputKey, setInputKey] = React.useState(0); // a new key empties the native file input after a send
  const [rights, setRights] = React.useState<Record<string, string>>({});
  const [problem, setProblem] = React.useState<string | null>(null);

  const send = useMutation({
    mutationFn: async () => {
      if (!file || !policy.data) return;
      const params: Record<string, string> = { filename: file.name };
      for (const [k] of RIGHTS_FIELDS) if (rights[k]?.trim()) params[k] = rights[k].trim();
      if (!params.grantScope) params.grantScope = "internal-only";
      await postBinary<SubmissionView>("/moodle-submissions", file, params);
    },
    onSuccess: () => {
      setFile(null);
      setInputKey((n) => n + 1);
      setProblem(null);
      void qc.invalidateQueries({ queryKey: ["moodle-submissions"] });
    },
    onError: (e) => setProblem(e instanceof ApiError ? e.message : errorMessage(e)),
  });
  const doImport = useMutation({
    mutationFn: async (id: string) => api.post(`/moodle-submissions/${id}/import`, {}),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ["moodle-submissions"] }),
  });
  const retry = useMutation({
    mutationFn: async (id: string) => api.post(`/moodle-submissions/${id}/retry`, {}),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ["moodle-submissions"] }),
    onError: (e) => setProblem(errorMessage(e)),
  });

  const choose = (f: File | null) => {
    setFile(f);
    setProblem(f && policy.data ? checkFile(f.name, f.size, policy.data.maxSizeMb) : null);
  };

  return (
    <section aria-labelledby="moodle-upload-h" data-testid="moodle-upload" className="space-y-3 rounded-md border border-border bg-card p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 id="moodle-upload-h" className="flex items-center gap-2 text-base font-semibold"><Upload className="size-4" aria-hidden /> Upload a Moodle backup</h3>
        <Badge variant={availability.variant} dot data-testid="moodle-availability">{availability.label}</Badge>
      </div>

      <ol aria-label="How a Moodle backup becomes a course" className="flex flex-wrap items-center gap-x-1 gap-y-1 text-xs">
        {WORKFLOW.map((w, n) => (
          <li key={w.id} className="flex items-center gap-1" title={w.text}>
            <span className="rounded border border-border bg-muted/40 px-2 py-1 font-medium">{w.title}</span>
            {n < WORKFLOW.length - 1 && <span aria-hidden className="text-muted-foreground">→</span>}
          </li>
        ))}
      </ol>

      {listNotReady ? (
        <div role="note" data-testid="moodle-upload-unavailable" className="flex items-start gap-2 rounded-md border border-warning/40 bg-warning-subtle p-3 text-sm">
          <Info className="mt-0.5 size-4 shrink-0" aria-hidden />
          <span>
            <strong>Moodle backups are not activated for this environment.</strong> {availability.message}
            <br />
            <span className="text-xs text-muted-foreground">This screen stays available so the feature is visible; nothing can be uploaded or imported until the platform owner activates it.</span>
          </span>
        </div>
      ) : policy.error ? (
        availability.kind === "no_access" ? (
          <div role="note" className="rounded-md border border-border p-3 text-sm">{availability.message}</div>
        ) : (
          <ErrorState error={policy.error} onRetry={() => policy.refetch()} />
        )
      ) : policy.isLoading ? (
        <Skeleton className="h-16 w-full" />
      ) : null}

      {!policy.error && !policy.isLoading && !state.enabled && (
        <div role="note" data-testid="moodle-upload-gated" className="flex items-start gap-2 rounded-md border border-warning/40 bg-warning-subtle p-3 text-sm">
          <Info className="mt-0.5 size-4 shrink-0" aria-hidden />
          <span>
            <strong>{state.heading}.</strong> {policy.data?.message}
            <br />
            <span className="text-xs text-muted-foreground">Real Moodle backup upload is not operational. Nothing can be uploaded until it is switched on by the platform.</span>
          </span>
        </div>
      )}

      {canSend && (
        <>
          {state.synthetic && (
            <div role="note" data-testid="moodle-upload-synthetic" className="flex items-start gap-2 rounded-md border border-warning/40 bg-warning-subtle p-3 text-sm">
              <AlertTriangle className="mt-0.5 size-4 shrink-0" aria-hidden />
              <span><strong>{state.heading}</strong> {policy.data?.message}</span>
            </div>
          )}
          <div className="grid gap-3 sm:grid-cols-3">
            {RIGHTS_FIELDS.map(([k, label]) => (
              <div key={k} className="space-y-1">
                <Label htmlFor={`mb-${k}`}>{label}</Label>
                <Input id={`mb-${k}`} value={rights[k] ?? ""} maxLength={500} onChange={(e) => setRights({ ...rights, [k]: e.target.value })} />
              </div>
            ))}
          </div>
          <div className="space-y-1">
            <Label htmlFor="mb-file">Backup file (.mbz, up to {policy.data?.maxSizeMb} MB)</Label>
            <Input key={inputKey} id="mb-file" type="file" accept=".mbz" onChange={(e) => choose(e.target.files?.[0] ?? null)} />
            {file && !problem && <p className="text-xs text-muted-foreground">{file.name} · {formatSize(file.size)}</p>}
          </div>
          {problem && <p role="alert" className="text-sm text-danger-text">{problem}</p>}
          <Button disabled={!file || !!problem || send.isPending} onClick={() => send.mutate()}>
            {send.isPending ? <><Loader2 className="animate-spin" /> Uploading…</> : <><Upload /> Upload for checking</>}
          </Button>
          {send.isPending && (
            <div role="progressbar" aria-label="Uploading the backup" aria-busy className="h-1.5 overflow-hidden rounded-full bg-muted">
              <div className="h-full w-1/3 animate-pulse rounded-full bg-primary" />
            </div>
          )}
          <p className="text-xs text-muted-foreground">
            The server checks the archive, scans every file for malware, converts it and validates the package. It then waits for a
            platform reviewer; nothing is imported or published from this page.
          </p>
        </>
      )}

      {doImport.error && <p role="alert" className="text-sm text-danger-text">{errorMessage(doImport.error)}</p>}

      <div className="space-y-2">
        <h4 className="text-sm font-semibold">Your institution's Moodle submissions</h4>
        {listNotReady ? (
          <p className="rounded-md border border-dashed border-border p-3 text-sm text-muted-foreground" data-testid="moodle-history-unavailable">
            Submission history is unavailable until Moodle backups are activated for this environment.
          </p>
        ) : policy.error ? (
          <p className="rounded-md border border-dashed border-border p-3 text-sm text-muted-foreground">Submission history is unavailable.</p>
        ) : list.isLoading || (policy.isLoading && !list.data) ? (
          <div className="space-y-2" aria-busy><Skeleton className="h-20 w-full" /><Skeleton className="h-20 w-full" /></div>
        ) : list.error ? (
          <ErrorState error={list.error} onRetry={() => list.refetch()} />
        ) : !list.data || list.data.length === 0 ? (
          <p className="rounded-md border border-dashed border-border p-4 text-sm text-muted-foreground" data-testid="moodle-history-empty">
            No Moodle backups have been uploaded by your institution yet. A submission appears here as soon as one is sent, with its
            scan, conversion, validation, platform review and import status.
          </p>
        ) : (
          <ul className="space-y-2" aria-label="My Moodle backup submissions">
            {list.data.map((s) => {
              const st = submissionLabel(s.status);
              const stages = submissionStages(s);
              const pct = submissionProgress(s);
              return (
                <li key={s.id} data-testid="moodle-submission" data-status={s.status} className="space-y-2 rounded-md border border-border p-3 text-sm">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-medium break-all">{s.filename}</span>
                    {s.sizeBytes != null && <span className="text-xs text-muted-foreground">{formatSize(s.sizeBytes)}</span>}
                    <Badge variant={st.variant} dot>{st.label}</Badge>
                    {platformVerdict(s) && <Badge variant={platformVerdict(s)!.variant} dot>{platformVerdict(s)!.label}</Badge>}
                    {s.attempt > 1 && <span className="text-xs text-muted-foreground">attempt {s.attempt}</span>}
                    <span className="ml-auto text-xs text-muted-foreground">Uploaded {new Date(s.createdAt).toLocaleString()}</span>
                  </div>
                  <ol aria-label="Pipeline status" className="grid gap-1.5 sm:grid-cols-5">
                    {stages.map((g) => (
                      <li key={g.id} data-stage={g.id} data-state={g.state} className="flex items-center gap-1.5 rounded border border-border px-2 py-1 text-xs">
                        {STAGE_ICON[g.state]}
                        <span className="min-w-0"><span className="block font-medium">{g.label}</span><span className="block text-muted-foreground">{g.text}</span></span>
                      </li>
                    ))}
                  </ol>
                  <div role="progressbar" aria-label={`Progress for ${s.filename}`} aria-valuemin={0} aria-valuemax={100} aria-valuenow={pct} className="h-1.5 overflow-hidden rounded-full bg-muted">
                    <div className="h-full rounded-full bg-primary transition-[width]" style={{ width: `${pct}%` }} />
                  </div>
                  <p className="text-xs">{s.importErrorMessage ?? s.errorMessage ?? s.nextStep}</p>
                  {s.platformReview?.reason && platformVerdict(s) && <p className="text-xs text-muted-foreground">Reviewer note: {s.platformReview.reason}</p>}
                  {s.importErrorCode && <p className="text-xs text-muted-foreground">Code: {s.importErrorCode}</p>}
                  {s.errorCode && <p className="text-xs text-muted-foreground">Code: {s.errorCode}</p>}
                  <div className="flex flex-wrap items-center gap-2">
                    {s.canImport && (
                      <Button size="sm" disabled={doImport.isPending} onClick={() => doImport.mutate(s.id)} data-testid="moodle-import-button">
                        {s.status === "import_failed" ? "Retry import" : "Import as draft course"}
                      </Button>
                    )}
                    {s.canRetry && state.enabled && (
                      <Button size="sm" variant="outline" disabled={retry.isPending} onClick={() => retry.mutate(s.id)}>Retry</Button>
                    )}
                    {s.status === "imported" && s.courseId && (
                      <Link className="text-xs font-medium text-primary underline-offset-2 hover:underline" to="/app/lms/courses">Open Courses to review the draft</Link>
                    )}
                  </div>
                  {s.status === "imported" && s.courseId && <p className="text-xs">A draft course was created. Review it under Courses, then publish it yourself when it is ready.</p>}
                </li>
              );
            })}
          </ul>
        )}
      </div>
    </section>
  );
}
