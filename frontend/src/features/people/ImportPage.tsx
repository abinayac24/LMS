import { useMutation, useQuery } from "@tanstack/react-query";
import { CheckCircle2, Download, FileUp, ShieldAlert } from "lucide-react";
import * as React from "react";
import { toast } from "sonner";
import { PageHeader, StatusBadge } from "@/components/app/Common";
import { ErrorState, InlineError } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Select, Textarea } from "@/components/ui/form-controls";
import { FieldShell } from "@/components/app/Common";
import { useInvalidate } from "@/features/resource/ResourcePage";
import { api, errorMessage } from "@/lib/api";
import { formatDateTime } from "@/lib/utils";

type ImportType = "students" | "faculty";

interface RowResult { row: number; status: "valid" | "error" | "skipped" | "created" | "failed"; errors: string[]; preview: Record<string, any> }
interface JobDetail {
  id: string; status: string; totalRows: number;
  summary: { created?: number; skipped?: number; failed?: number; invitationsQueued?: number };
  deliveries: { pending: number; sent: number; failed: number; expired: number; cancelled: number };
  failedInvitations: { email: string; fullName: string; status: string; error?: string | null }[];
}
interface ImportResult {
  jobId: string; importType: string; dryRun: boolean; status: string;
  totalRows: number; validRows: number; errorRows: number; rows: RowResult[];
  created?: { row: number; email: string; fullName: string; temporaryPassword?: string | null; emailSent: boolean; invitationStatus?: string | null }[] | null;
  skippedRows?: number; failedRows?: number; accountsCreated?: number; invitationsQueued?: number;
}

function downloadCsv(name: string, content: string) {
  const url = URL.createObjectURL(new Blob([content], { type: "text/csv;charset=utf-8" }));
  const a = Object.assign(document.createElement("a"), { href: url, download: name });
  a.click();
  URL.revokeObjectURL(url);
}

const STEPS = ["Upload", "Preview", "Validate", "Confirm import", "Results"] as const;

function Stepper({ step }: { step: number }) {
  return (
    <ol className="flex flex-wrap items-center gap-2 text-sm" aria-label="Import steps" data-testid="import-steps">
      {STEPS.map((label, i) => (
        <li key={label} className="flex items-center gap-2">
          <span className={`flex size-6 items-center justify-center rounded-full text-xs font-semibold ${i < step ? "bg-success text-success-foreground" : i === step ? "bg-primary text-primary-foreground" : "bg-muted text-muted-foreground"}`}>{i + 1}</span>
          <span className={i === step ? "font-semibold" : "text-muted-foreground"}>{label}</span>
          {i < STEPS.length - 1 && <span className="text-muted-foreground" aria-hidden>→</span>}
        </li>
      ))}
    </ol>
  );
}

const csvCell = (v: unknown) => `"${String(v ?? "").replace(/"/g, '""')}"`;

/** Rows that were not imported, with the reason, as a CSV the admin can correct and upload again. */
function errorReport(rows: RowResult[]) {
  const bad = rows.filter((r) => r.status === "error" || r.status === "failed" || r.status === "skipped");
  return ["row,email,full_name,campus,status,problems", ...bad.map((r) => [r.row, r.preview.email, r.preview.fullName, r.preview.campus, r.status, r.errors.join("; ")].map(csvCell).join(","))].join("\n");
}

export function ImportPage({ embedded = false }: { embedded?: boolean }) {
  const invalidate = useInvalidate();
  const [type, setType] = React.useState<ImportType>("students");
  const [csv, setCsv] = React.useState("");
  const [result, setResult] = React.useState<ImportResult | null>(null);
  const [error, setError] = React.useState<string | null>(null);
  const [jobId, setJobId] = React.useState<string | null>(null);

  const template = useQuery({ queryKey: ["/imports/template", type], queryFn: async () => (await api.get<any>(`/imports/${type}/template`)).data });
  const history = useQuery({ queryKey: ["/imports"], queryFn: async () => (await api.get<any[]>("/imports", { pageSize: 10 })).data });

  // Email delivery is tracked apart from account creation: the background worker sends the emails.
  const job = useQuery({
    queryKey: ["/imports/job", jobId],
    enabled: !!jobId,
    queryFn: async () => (await api.get<JobDetail>(`/imports/${jobId}`)).data,
    refetchInterval: (q) => ((q.state.data?.deliveries.pending ?? 0) > 0 ? 4000 : false),
  });
  const retry = useMutation({
    mutationFn: () => api.post<{ queued: number; skipped: number; remaining: number }>(`/imports/${jobId}/retry-invitations`),
    onSuccess: ({ data }) => {
      job.refetch();
      toast.success(`${data.queued} invitations queued again${data.remaining ? `; ${data.remaining} more remain - retry again` : ""}`);
    },
    onError: (e) => toast.error(errorMessage(e)),
  });

  const run = useMutation({
    mutationFn: (dryRun: boolean) => api.post<ImportResult>(`/imports/${type}`, { csv, dryRun }),
    onSuccess: ({ data }, dryRun) => {
      setResult(data);
      setError(null);
      setJobId(!dryRun && data.importType === "students" && data.status === "committed" ? data.jobId : null);
      history.refetch();
      if (!dryRun && data.status === "committed") {
        invalidate("/students", "/faculty", "/users");
        toast.success(data.importType === "students" ? `${data.accountsCreated ?? 0} students imported; invitations are being emailed` : `${data.created?.length ?? 0} records imported`);
      }
    },
    onError: (e) => { setResult(null); setError(errorMessage(e)); },
  });

  function onFile(file: File | undefined) {
    if (!file) return;
    if (file.size > 1_000_000) { setError("File is too large (maximum 1 MB)."); return; }
    file.text().then((t) => { setCsv(t); setResult(null); setError(null); });
  }

  // Students: valid rows are imported, bad rows reported, existing ones skipped. Faculty: all-or-nothing.
  const canCommit = result?.dryRun && result.validRows > 0 && (type === "students" || result.errorRows === 0);

  return (
    <div className="space-y-5">
      {!embedded && <PageHeader title="Bulk import" description="Add many students or faculty at once from a CSV file. Always validate first: nothing is created until the file is clean." />}
      <Stepper step={result && !result.dryRun ? 4 : result ? (canCommit ? 3 : 2) : csv.trim() ? 1 : 0} />

      <div className="grid gap-5 lg:grid-cols-[1fr_20rem]">
        <Card>
          <CardHeader>
            <CardTitle>1 · Choose and validate</CardTitle>
            <CardDescription>{type === "students" ? "Valid rows are imported, rows with errors are reported and students that already exist are skipped. Each student gets an automatic login that is emailed to them; you never see or set passwords." : "The import is all-or-nothing: either every row is created, or none."}</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <FieldShell id="import-type" label="What are you importing?">
                <Select id="import-type" value={type} onChange={(e) => { setType(e.target.value as ImportType); setResult(null); setError(null); }}>
                  <option value="students">Students (with enrollment)</option>
                  <option value="faculty">Faculty</option>
                </Select>
              </FieldShell>
              <FieldShell id="import-file" label="CSV file">
                <label className="flex h-9 cursor-pointer items-center gap-2 rounded-md border border-input bg-card px-3 text-sm shadow-sm hover:bg-accent">
                  <FileUp className="size-4" aria-hidden /> Choose file…
                  <input id="import-file" type="file" accept=".csv,text/csv" className="sr-only" onChange={(e) => onFile(e.target.files?.[0])} />
                </label>
              </FieldShell>
            </div>
            <FieldShell id="import-csv" label="…or paste CSV" hint={`CSV only (in Excel use Save as CSV). Up to ${template.data?.maxRows ?? 1000} rows. Required columns: ${(template.data?.required ?? []).join(", ")}.`}>
              <Textarea id="import-csv" value={csv} rows={8} className="font-mono text-xs" onChange={(e) => { setCsv(e.target.value); setResult(null); }} spellCheck={false} />
            </FieldShell>
            <InlineError message={error} />
            <div className="flex flex-wrap gap-2">
              <Button loading={run.isPending && run.variables === true} disabled={!csv.trim()} onClick={() => run.mutate(true)}>
                <CheckCircle2 /> Validate
              </Button>
              <Button variant="secondary" loading={run.isPending && run.variables === false} disabled={!canCommit} onClick={() => run.mutate(false)}>
                Import {result?.validRows ?? ""} rows
              </Button>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-sm">CSV format</CardTitle>
            <CardDescription>Optional columns: {(template.data?.optional ?? []).join(", ") || "—"}</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <pre className="overflow-x-auto rounded-md bg-muted p-3 text-xs">{template.data?.example}</pre>
            <Button variant="outline" size="sm" onClick={() => downloadCsv(`${type}-template.csv`, `${template.data?.example ?? ""}\n`)}>
              <Download /> Download template
            </Button>
            {type === "students" && (
              <div className="text-xs text-muted-foreground" data-testid="import-campuses">
                <p className="font-medium text-foreground">Campus is required on every row</p>
                <p>Use the campus code or exact name of an active campus. Rows with a missing, unknown or inactive campus are rejected; nothing is assigned by default.</p>
                <p className="mt-1">{(template.data?.campuses ?? []).length ? (template.data.campuses as { code: string; name: string }[]).map((c) => `${c.code} (${c.name})`).join(", ") : "No active campus exists yet: create one under Institution > Campuses."}</p>
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {result && (
        <Card>
          <CardHeader>
            <CardTitle className="flex flex-wrap items-center gap-2">
              2 · Result <StatusBadge status={result.status} />
            </CardTitle>
            <CardDescription>
              {result.totalRows} rows · {result.validRows} valid · {result.errorRows} with errors{!!result.skippedRows && ` · ${result.skippedRows} already exist (skipped)`}
              {result.dryRun && result.validRows > 0 && (type === "students" || result.errorRows === 0) && " — ready to import."}
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {result.importType === "students" && !result.dryRun && result.status === "committed" && (
              <div className="space-y-3 rounded-md border border-success/40 bg-success-subtle p-4 text-sm text-success-text">
                <p className="font-semibold">Import finished</p>
                <ul className="grid gap-1 sm:grid-cols-2">
                  <li>Total uploaded: {result.totalRows}</li>
                  <li>Imported students: {result.accountsCreated ?? 0}</li>
                  <li>Accounts created: {result.accountsCreated ?? 0}</li>
                  <li>Invitations queued: {result.invitationsQueued ?? 0}</li>
                  <li>Skipped (already exist): {result.skippedRows ?? 0}</li>
                  <li>Failed records: {result.failedRows ?? 0}</li>
                </ul>
                {job.data && (
                  <div className="border-t border-success/30 pt-3">
                    <p className="font-semibold">Email delivery</p>
                    <p>Sent {job.data.deliveries.sent} · Waiting {job.data.deliveries.pending} · Failed {job.data.deliveries.failed + job.data.deliveries.expired}</p>
                    {job.data.deliveries.pending > 0 && <p className="text-xs">Emails are sent in the background; this updates automatically.</p>}
                    {job.data.failedInvitations.length > 0 && (
                      <div className="mt-2 space-y-2">
                        <ul className="list-disc pl-5">
                          {job.data.failedInvitations.slice(0, 10).map((f) => <li key={f.email}>{f.email}: {f.error ?? f.status}</li>)}
                        </ul>
                        <Button size="sm" variant="outline" loading={retry.isPending} onClick={() => retry.mutate()}>Retry failed invitations</Button>
                      </div>
                    )}
                  </div>
                )}
              </div>
            )}
            {result.importType !== "students" && result.created && result.created.some((c) => c.emailSent) && (
              <div className="rounded-md border border-success/40 bg-success-subtle p-4 text-sm text-success-text">
                Login details were emailed to {result.created.filter((c) => c.emailSent).length} of {result.created.length} users. Each must set a new password at first sign-in.
              </div>
            )}
            {result.importType !== "students" && result.created && result.created.some((c) => c.temporaryPassword) && (
              <div className="space-y-2 rounded-md border border-warning/40 bg-warning-subtle p-4 text-sm text-warning-text">
                <p className="flex items-center gap-2 font-semibold"><ShieldAlert className="size-4" /> Email not delivered - temporary passwords shown only once</p>
                <p>These users did not receive an email. Download and share their passwords securely; they must change them at first sign-in.</p>
                <Button
                  size="sm" variant="outline"
                  onClick={() => downloadCsv(`${type}-credentials.csv`, ["email,full_name,temporary_password", ...result.created!.filter((c) => c.temporaryPassword).map((c) => `${c.email},"${c.fullName}",${c.temporaryPassword}`)].join("\n"))}
                >
                  <Download /> Download credentials CSV
                </Button>
              </div>
            )}
            <div className="max-h-96 overflow-auto rounded-md border border-border">
              <table className="w-full text-sm">
                <thead className="sticky top-0 bg-muted text-left text-xs uppercase tracking-wide text-muted-foreground">
                  <tr><th className="px-3 py-2">Row</th><th className="px-3 py-2">Email</th><th className="px-3 py-2">Name</th>{type === "students" && <th className="px-3 py-2">Campus</th>}<th className="px-3 py-2">Result</th></tr>
                </thead>
                <tbody>
                  {result.rows.map((r) => (
                    <tr key={r.row} className="border-t border-border align-top">
                      <td className="px-3 py-2 tabular-nums">{r.row}</td>
                      <td className="px-3 py-2">{r.preview.email}</td>
                      <td className="px-3 py-2">{r.preview.fullName}</td>
                      {type === "students" && <td className="px-3 py-2">{r.preview.campus ?? "—"}</td>}
                      <td className="px-3 py-2">
                        {r.status === "valid" ? <Badge variant="success" dot>Valid</Badge>
                          : r.status === "created" ? <Badge variant="success" dot>Created</Badge>
                          : r.status === "skipped" ? (
                            <div>
                              <Badge variant="warning" dot>Skipped</Badge>
                              <ul className="mt-1 list-disc pl-4 text-xs text-muted-foreground">{r.errors.map((e, i) => <li key={i}>{e}</li>)}</ul>
                            </div>
                          ) : (
                            <ul className="list-disc space-y-0.5 pl-4 text-danger-text">{r.errors.map((e, i) => <li key={i}>{e}</li>)}</ul>
                          )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {result.rows.some((r) => r.status === "error" || r.status === "failed" || r.status === "skipped") && (
              <Button size="sm" variant="outline" onClick={() => downloadCsv(`${type}-import-errors.csv`, errorReport(result.rows))}>
                <Download /> Download error report
              </Button>
            )}
            {result.totalRows > result.rows.length && (
              <p className="text-xs text-muted-foreground">Showing every row with errors or skipped, and the first 50 others.</p>
            )}
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader><CardTitle className="text-sm">Recent imports</CardTitle></CardHeader>
        <CardContent>
          {history.error ? <ErrorState error={history.error} /> : (
            <ul className="divide-y divide-border text-sm">
              {(history.data ?? []).map((j) => (
                <li key={j.id} className="flex flex-wrap items-center justify-between gap-2 py-2">
                  <span><span className="font-medium capitalize">{j.importType}</span> · {j.totalRows} rows · {j.errorRows} errors</span>
                  <span className="flex items-center gap-3"><StatusBadge status={j.status} /><span className="text-xs text-muted-foreground">{formatDateTime(j.createdAt)}</span></span>
                </li>
              ))}
              {history.data?.length === 0 && <li className="py-3 text-muted-foreground">No imports yet.</li>}
            </ul>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
