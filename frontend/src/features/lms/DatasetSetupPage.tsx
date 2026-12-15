import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  CheckCircle2, Code2, FileArchive, Loader2, PackageCheck, RefreshCw, Settings2, Trash2, Upload,
} from "lucide-react";
import * as React from "react";
import { Link } from "react-router-dom";
import { toast } from "sonner";
import { EmptyState, ErrorState, InlineError } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input, Label, Select } from "@/components/ui/form-controls";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Skeleton } from "@/components/ui/skeleton";
import { DatasetCatalogPanel } from "@/features/lms/DatasetCatalogPanel";
import { AdminSection, InfoItem, PageSkeleton, StatPanel, TAB_LIST, TAB_TRIGGER } from "@/features/lms/DatasetAdminUi";
import { importProgress, overviewStats, relativeTime } from "@/features/lms/datasetStats";
import { MoodleImportPanel } from "@/features/lms/MoodleImportPanel";
import { retryOutlook, type Governance } from "@/features/lms/governance";
import { api, errorMessage, postBinary } from "@/lib/api";
import { P } from "@/lib/permissions";
import { useAuth } from "@/stores/authStore";

type Mode = "default" | "manual" | "both";
type TabId = "overview" | "catalogue" | "history" | "moodle" | "configuration";
const TABS: { id: TabId; label: string }[] = [
  { id: "overview", label: "Overview" }, { id: "catalogue", label: "Dataset Catalogue" }, { id: "history", label: "Import History" },
  { id: "moodle", label: "Moodle Backups" }, { id: "configuration", label: "Configuration" },
];
type SetupStatus = "not_configured" | "saved" | "processing" | "completed" | "failed";

interface DatasetItem {
  id: string; domain: string; key: string; title: string; status: "pending" | "processing" | "completed" | "failed";
  errorCode: string | null; errorMessage: string | null; attempts: number; importId: string | null; importStatus: string | null;
  courseId: string | null; courseCode: string | null; courseTitle: string | null; courseRemoved: boolean; updatedAt: string;
  courseStatus: string | null; createdAt: string; packageSha256: string; datasetVersion: string | null; updateAvailable: boolean; governanceRevoked?: boolean; retryable?: boolean; retryBlockedReason?: string | null;
}
interface PreviewRow {
  key: string; title: string; courseCode: string | null; version: string | null; sha256: string | null; sizeBytes: number | null;
  counts: { modules?: number; lessons?: number } | null;
  action: "will_import" | "will_retry" | "already_imported" | "in_progress" | "unavailable"; reason: string | null;
  via?: string[];
}
interface PreviewChosen {
  key: string; title: string; kind: "dataset" | "combined"; action: PreviewRow["action"];
  components: { key: string; title: string; action: PreviewRow["action"] }[];
}
interface Preview {
  datasets: PreviewRow[];
  selection?: PreviewChosen[];
  summary: { selected: number; willImport: number; willRetry: number; alreadyImported: number; inProgress: number; unavailable: number; modules: number; lessons: number; canStart: boolean };
}
const ACTION: Record<PreviewRow["action"], { label: string; variant: "success" | "info" | "neutral" | "warning" | "danger" }> = {
  will_import: { label: "Will be imported", variant: "success" },
  will_retry: { label: "Will be retried", variant: "info" },
  already_imported: { label: "Already imported", variant: "neutral" },
  in_progress: { label: "In progress", variant: "warning" },
  unavailable: { label: "Unavailable", variant: "danger" },
};
interface DefaultDataset {
  key: string; domain: string; title: string; courseCode: string | null; sizeBytes: number; started: boolean;
  version: string | null; subject: string | null; level: string | null; updateAvailable: boolean;
  category?: string | null; provider?: string; dependencies?: string[];
  source?: { type: string; reference: string } | null; governance?: Governance | null;
}
type CombinedStatus = "not_imported" | "queued" | "processing" | "imported" | "failed" | "partial";
interface CombinedDataset {
  key: string; domain: string; title: string; description: string | null; version: string | null; category: string | null;
  subject: string | null; level: string | null; provider: string; importReady: boolean; problems: { code: string; message: string }[];
  dependencies: string[]; status: CombinedStatus;
  components: { key: string; title: string; version: string | null; importReady: boolean; status: Exclude<CombinedStatus, "partial">; courseId: string | null; courseCode: string | null; courseStatus: string | null; errorMessage: string | null }[];
}
const VIA_LABEL = (via: string[] | undefined) => {
  const v = (via ?? []).filter((x) => x !== "selected");
  if (v.length === 0) return null;
  return v.map((x) => (x.startsWith("component:") ? `part of ${x.slice(10)}` : x.startsWith("dependency:") ? `required by ${x.slice(11)}` : x)).join("; ");
};
interface DatasetRun {
  id: string; itemId: string; key: string; attempt: number; kind: "import" | "retry" | "update_copy";
  datasetVersion: string | null; packageSha256: string; packageSizeBytes: number | null; importId: string | null;
  courseId: string | null; courseCodeOverride: string | null; status: "queued" | "processing" | "completed" | "failed" | "cancelled";
  errorCode: string | null; errorMessage: string | null; requestedBy: string;
  queuedAt: string; startedAt: string | null; finishedAt: string | null;
}
interface ChangeSet { added: { key: string; title: string }[]; removed: { key: string }[]; unchanged: number }
interface UpdateReview {
  key: string; title: string; updateAvailable: boolean; canUpdate: boolean; message: string | null;
  installed: { sha256: string; version: string | null; courseId: string | null; courseCode: string | null; courseTitle: string | null; courseRemoved: boolean; counts: Record<string, number> | null };
  latest: { sha256: string; version: string | null; sizeBytes: number | null; courseCode: string | null; counts: Record<string, number> | null } | null;
  changes: { modules: ChangeSet; sections: ChangeSet; lessons: ChangeSet } | null;
  suggestedCourseCode: string | null; alreadyImportedAsCopy: boolean; updateInProgress: boolean; updates: DatasetRun[]; note: string;
}
interface DatasetSetup {
  configured: boolean; status: SetupStatus; coursesMode: Mode | null; codingMode: Mode | null; version: number | null;
  items: DatasetItem[]; historyAvailable: boolean; runs: DatasetRun[]; defaults: DefaultDataset[]; combined?: CombinedDataset[];
  coding: { defaultAvailable: boolean; manualAvailable: boolean; message: string };
}
interface ImportPackage {
  id: string; status: string; filename: string; sizeBytes: number | null; errorCode: string | null; errorMessage: string | null;
  createdAt: string; report: { import?: { courseId?: string | null } } | null;
}

const MODES: { value: Mode; title: string; text: string }[] = [
  { value: "default", title: "Default dataset", text: "Use the standard content maintained centrally." },
  { value: "manual", title: "Manual upload", text: "Upload your institution's own packages." },
  { value: "both", title: "Both", text: "Import the default dataset and add your own uploads." },
];

const STATUS_BADGE: Record<SetupStatus, { label: string; variant: "neutral" | "info" | "success" | "danger" | "warning"; text: string }> = {
  not_configured: { label: "Not configured", variant: "neutral", text: "Choose how Courses and Coding content should be populated. Nothing is imported until you start it." },
  saved: { label: "Configuration saved", variant: "info", text: "Your choice is saved. Start processing, or upload your own packages below." },
  processing: { label: "Processing", variant: "warning", text: "The default dataset is being validated and imported. You can leave this page; progress is kept." },
  completed: { label: "Completed", variant: "success", text: "The default dataset was imported as draft courses. Review and publish them when ready." },
  failed: { label: "Failed", variant: "danger", text: "Some processing failed. Review the message below and retry. Nothing is duplicated on retry." },
};

const STAGE: Record<string, string> = {
  uploaded: "Queued for validation", validating: "Validating package", ready: "Validated, import next",
  importing: "Importing course", completed: "Imported as a draft course", failed: "Failed",
};

const formatSize = (n: number | null) => (n == null ? "" : n >= 1048576 ? `${(n / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(n / 1024))} KB`);

export function Eyebrow({ children }: { children: React.ReactNode }) {
  return <p className="text-xs font-semibold uppercase tracking-wider text-primary">{children}</p>;
}

function ItemStatus({ item }: { item: DatasetItem }) {
  if (item.status === "completed") return <Badge variant="success" dot>Imported (draft)</Badge>;
  if (item.status === "failed") return <Badge variant="danger" dot>Failed</Badge>;
  return <Badge variant="warning" dot>{(item.importStatus && STAGE[item.importStatus]) || "Queued"}</Badge>;
}

export function DatasetSetupPage() {
  const qc = useQueryClient();
  const can = useAuth((s) => s.can);
  const canManage = can(P.COURSE_CREATE) && can(P.COURSE_CONTENT_MANAGE);

  const [fast, setFast] = React.useState(false);
  const setup = useQuery({
    queryKey: ["dataset-setup"],
    queryFn: async () => (await api.get<DatasetSetup>("/dataset-setup")).data,
    refetchInterval: fast ? 4000 : false,
  });
  const data = setup.data;
  const runActive = !!data?.runs.some((r) => r.status === "queued" || r.status === "processing");
  React.useEffect(() => setFast(data?.status === "processing" || runActive), [data?.status, runActive]);
  const [reviewKey, setReviewKey] = React.useState<string | null>(null);
  const [tab, setTab] = React.useState<TabId>("overview");
  const [historyKey, setHistoryKey] = React.useState<string | null>(null);

  const [courses, setCourses] = React.useState<Mode | null>(null);
  const [coding, setCoding] = React.useState<Mode | null>(null);
  React.useEffect(() => {
    if (data) { setCourses(data.coursesMode); setCoding(data.codingMode); }
  }, [data?.coursesMode, data?.codingMode, data?.version]); // eslint-disable-line react-hooks/exhaustive-deps

  const [busy, setBusy] = React.useState<null | "save" | "start" | "retry" | "preview">(null);
  const [error, setError] = React.useState<string | null>(null);
  const dirty = !!data && (courses !== data.coursesMode || coding !== data.codingMode);

  // The catalogue cards show this institution's state, so they follow every status change here.
  const itemStates = data?.items.map((i) => `${i.key}:${i.status}`).join(",") ?? "";
  React.useEffect(() => {
    qc.invalidateQueries({ queryKey: ["dataset-catalog"] });
  }, [itemStates]); // eslint-disable-line react-hooks/exhaustive-deps

  const refresh = () => qc.invalidateQueries({ queryKey: ["dataset-setup"] });

  async function save() {
    if (!courses || !coding) return;
    setBusy("save"); setError(null);
    try {
      const res = await api.put<DatasetSetup>("/dataset-setup", { coursesMode: courses, codingMode: coding, version: data?.version ?? null });
      qc.setQueryData(["dataset-setup"], res.data);
      toast.success("Dataset configuration saved. Nothing has been imported yet.");
    } catch (err) { setError(errorMessage(err)); } finally { setBusy(null); }
  }

  const [picked, setPicked] = React.useState<string[]>([]);
  const [preview, setPreview] = React.useState<Preview | null>(null);
  const toggle = (key: string) => setPicked((p) => (p.includes(key) ? p.filter((k) => k !== key) : [...p, key]));

  async function openSummary() {
    setBusy("preview"); setError(null);
    try {
      setPreview((await api.post<Preview>("/dataset-setup/preview", { keys: picked })).data);
    } catch (err) { setError(errorMessage(err)); } finally { setBusy(null); }
  }

  async function run(kind: "start" | "retry", keys?: string[]) {
    setBusy(kind); setError(null);
    try {
      const res = await api.post<DatasetSetup>(`/dataset-setup/${kind}`, keys ? { keys } : undefined);
      qc.setQueryData(["dataset-setup"], res.data);
      setPreview(null); setPicked([]);
      toast.success(kind === "start" ? "Import started." : "Retry started.");
    } catch (err) { setError(errorMessage(err)); } finally { setBusy(null); }
  }

  const wantsDefault = data?.coursesMode === "default" || data?.coursesMode === "both";
  const wantsManual = data?.coursesMode === "manual" || data?.coursesMode === "both";
  const retry = retryOutlook(data?.items ?? []);
  const hasFailed = retry.retryable > 0;
  const processing = data?.status === "processing";
  const institution = useAuth((st) => st.session?.tenant.name);
  const badge = data
    ? data.status === "failed" && retry.retryable === 0 && retry.blocked > 0
      ? { ...STATUS_BADGE.failed, text: "An import failed and cannot be retried until the platform approves its package again. Ask your platform administrator; nothing was imported." }
      : STATUS_BADGE[data.status]
    : null;

  const stats = data ? overviewStats({ defaults: data.defaults, combined: data.combined, items: data.items }) : null;
  const pickProps = {
    picked,
    onToggle: toggle,
    canPick: canManage && wantsDefault && !processing,
    hint: !canManage
      ? "You need course management access to import."
      : processing
        ? "An import is running."
        : "Choose Default dataset or Both under Configuration and save to import.",
    onReview: openSummary,
    reviewBusy: busy === "preview",
    reviewDisabled: !canManage || processing || (dirty && !!data?.configured),
    onHistory: (key: string) => { setHistoryKey(key); setTab("history"); },
  };
  const modeLabel = (m: Mode | null) => MODES.find((x) => x.value === m)?.title ?? "Not configured";

  return (
    <div className="space-y-4">
      {setup.isLoading || !data ? (
        setup.error ? <ErrorState error={setup.error} onRetry={() => setup.refetch()} /> : <PageSkeleton />
      ) : (
        <>
          <header className="space-y-2">
            <nav aria-label="Breadcrumb" className="text-xs text-muted-foreground">
              Institution Management <span aria-hidden>/</span> <span className="text-foreground">Dataset Setup</span>
            </nav>
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div className="min-w-0 space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <h1 className="text-xl font-semibold tracking-tight">Dataset Setup</h1>
                  <Badge variant={badge!.variant} dot data-testid="setup-status">{badge!.label}</Badge>
                  {institution && <Badge variant="outline" data-testid="overview-institution">{institution}</Badge>}
                </div>
                <p className="text-sm text-muted-foreground">Manage learning content and dataset imports for your institution.</p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <Button variant="outline" size="sm" onClick={() => setup.refetch()} loading={setup.isFetching} aria-label="Refresh dataset setup">
                  <RefreshCw /> Refresh
                </Button>
                <Button size="sm" onClick={openSummary} loading={busy === "preview"} disabled={!canManage || processing || picked.length === 0 || (dirty && data.configured)}>
                  <PackageCheck /> Import selected datasets{picked.length > 0 ? ` (${picked.length})` : ""}
                </Button>
              </div>
            </div>
          </header>

          <Tabs value={tab} onValueChange={(v) => setTab(v as TabId)}>
            <TabsList className={TAB_LIST} aria-label="Dataset Setup sections">
              {TABS.map((t) => (
                <TabsTrigger key={t.id} value={t.id} className={TAB_TRIGGER} data-testid={`tab-${t.id}`}>{t.label}</TabsTrigger>
              ))}
            </TabsList>

            <TabsContent value="overview" className="mt-4 space-y-4">
              <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4" aria-label="Dataset summary">
                <StatPanel testId="stat-available" label="Available datasets" value={stats!.available} hint="Import-ready in the shared catalogue" />
                <StatPanel testId="stat-imported" label="Imported datasets" value={stats!.imported} hint="Draft courses created here" />
                <StatPanel testId="stat-pending" label="Pending imports" value={stats!.pending} hint="Queued or being processed" />
                <StatPanel testId="stat-failed" label="Failed imports" value={stats!.failed} hint={stats!.failed > 0 ? "Open Import History to retry" : "Nothing needs attention"} tone="danger" />
              </div>

              <AdminSection
                title="Institution Content Configuration"
                action={<Button variant="outline" size="sm" onClick={() => setTab("configuration")}><Settings2 /> Edit configuration</Button>}
              >
                <div className="grid gap-6 md:grid-cols-2">
                  {([["Courses", data.coursesMode], ["Coding", data.codingMode]] as const).map(([name, mode]) => (
                    <dl key={name} className="grid grid-cols-2 gap-x-4 gap-y-3" aria-label={`${name} configuration`}>
                      <div className="col-span-2 flex items-center gap-2 border-b border-border pb-1.5 text-sm font-semibold">
                        {name === "Coding" && <Code2 className="size-4 text-muted-foreground" aria-hidden />}{name}
                      </div>
                      <InfoItem label="Current source">{modeLabel(mode)}</InfoItem>
                      <InfoItem label="Status"><Badge variant={mode ? "success" : "neutral"} dot>{mode ? "Saved" : "Not configured"}</Badge></InfoItem>
                      <InfoItem label="Last import activity">{stats!.lastActivity && name === "Courses" ? relativeTime(stats!.lastActivity) : "—"}</InfoItem>
                      <InfoItem label="Configuration version">{data.version ?? "—"}</InfoItem>
                    </dl>
                  ))}
                </div>
                <p className="mt-4 flex items-start gap-2 text-xs text-muted-foreground"><Code2 className="mt-0.5 size-3.5 shrink-0" aria-hidden /> {data.coding.message}</p>
                <p className="mt-2 text-xs text-muted-foreground" role="status">{badge!.text}</p>
              </AdminSection>

              {retry.notice && <p role="alert" className="rounded-md border border-danger/40 bg-danger-subtle p-2 text-xs text-danger-text">{retry.notice}</p>}
              {data.configured && data.status === "completed" && (
                <div role="status" className="flex items-start gap-2 rounded-md border border-success/40 bg-success-subtle p-3 text-sm text-success-text">
                  <CheckCircle2 className="mt-0.5 size-4" aria-hidden />
                  <span>Ready for use. Open <Link className="underline" to="/app/lms/courses">Courses</Link> to review the imported drafts, then publish and assign them.</span>
                </div>
              )}
            </TabsContent>

            <TabsContent value="catalogue" className="mt-4">
              <DatasetCatalogPanel pick={pickProps} />
            </TabsContent>

            <TabsContent value="history" className="mt-4 space-y-4">
              {data.items.length > 0 ? (
                <ImportHistory
                  items={data.items} runs={data.runs} historyAvailable={data.historyAvailable} onReview={setReviewKey}
                  canManage={canManage && !processing} retrying={busy === "retry"} onRetry={(key) => run("retry", [key])}
                  onRetryAll={hasFailed ? () => run("retry") : undefined} retryNotice={retry.notice}
                  filterKey={historyKey} onFilterKey={setHistoryKey}
                />
              ) : (
                <EmptyState title="No imports yet" description="Datasets imported into this institution appear here with their status, version and created course." />
              )}
              {wantsManual && <ManualUploads items={data.items} canManage={canManage} onChanged={refresh} />}
            </TabsContent>

            <TabsContent value="moodle" className="mt-4">
              <MoodleImportPanel pick={pickProps} />
            </TabsContent>

            <TabsContent value="configuration" className="mt-4">
              <AdminSection title="Dataset source configuration">
                <div className="grid max-w-2xl gap-4 sm:grid-cols-2">
                  <div className="space-y-1">
                    <Label htmlFor="courses-mode">Courses</Label>
                    <Select id="courses-mode" value={courses ?? ""} onChange={(e) => setCourses(e.target.value as Mode)} disabled={!canManage}>
                      {courses === null && <option value="" disabled>Choose a source</option>}
                      {MODES.map((m) => <option key={m.value} value={m.value}>{m.title}</option>)}
                    </Select>
                    <p className="text-xs text-muted-foreground">{MODES.find((m) => m.value === courses)?.text ?? "Choose how Courses content is populated."}</p>
                  </div>
                  <div className="space-y-1">
                    <Label htmlFor="coding-mode">Coding</Label>
                    <Select id="coding-mode" value={coding ?? ""} onChange={(e) => setCoding(e.target.value as Mode)} disabled={!canManage}>
                      {coding === null && <option value="" disabled>Choose a source</option>}
                      {MODES.map((m) => <option key={m.value} value={m.value}>{m.title}</option>)}
                    </Select>
                    <p className="text-xs text-muted-foreground">{data.coding.message}</p>
                  </div>
                </div>
                <div className="mt-4 space-y-2">
                  <InlineError message={error} />
                  {!canManage && <p className="text-xs text-muted-foreground">You can view this page but need course management access to change it.</p>}
                  <div className="flex flex-wrap items-center gap-3">
                    <Button size="sm" onClick={save} loading={busy === "save"} disabled={!canManage || !courses || !coding || (data.configured && !dirty)}>Save changes</Button>
                    {dirty && data.configured && <span className="text-xs text-muted-foreground">Unsaved changes</span>}
                    <span className="text-xs text-muted-foreground">
                      Saved: Courses · {modeLabel(data.coursesMode)}; Coding · {modeLabel(data.codingMode)}
                      {stats!.lastActivity ? ` · last import activity ${relativeTime(stats!.lastActivity)}` : ""}. Saving imports nothing.
                    </span>
                  </div>
                </div>
              </AdminSection>
            </TabsContent>
          </Tabs>

          <SelectionBar
            titles={picked.map((k) => data.defaults.find((d) => d.key === k)?.title ?? data.combined?.find((c) => c.key === k)?.title ?? k)}
            onClear={() => setPicked([])} onReview={openSummary} busy={busy === "preview"} disabled={!canManage || processing || (dirty && data.configured)}
          />

          <ImportSummaryDialog
            preview={preview} busy={busy === "start"} onClose={() => setPreview(null)}
            onConfirm={() => preview && run("start", preview.datasets.map((r) => r.key))}
          />
          <UpdateDialog
            datasetKey={reviewKey} canManage={canManage} onClose={() => setReviewKey(null)}
            onStarted={(next) => { qc.setQueryData(["dataset-setup"], next); setReviewKey(null); }}
          />
        </>
      )}
    </div>
  );
}

function SelectionBar({ titles, onClear, onReview, busy, disabled }: { titles: string[]; onClear: () => void; onReview: () => void; busy: boolean; disabled: boolean }) {
  if (titles.length === 0) return null;
  const shown = titles.slice(0, 3).join(", ");
  return (
    <div
      role="region" aria-label="Selected datasets" data-testid="selection-bar"
      className="sticky bottom-4 z-20 mx-auto flex w-full max-w-3xl flex-col gap-3 rounded-2xl border border-border bg-card/95 p-3 shadow-lg backdrop-blur sm:flex-row sm:items-center sm:justify-between"
    >
      <div className="min-w-0">
        <p className="text-sm font-semibold" aria-live="polite">{titles.length} {titles.length === 1 ? "dataset" : "datasets"} selected</p>
        <p className="truncate text-xs text-muted-foreground" title={titles.join(", ")}>{shown}{titles.length > 3 ? ` and ${titles.length - 3} more` : ""}</p>
      </div>
      <div className="flex shrink-0 gap-2">
        <Button variant="ghost" size="sm" onClick={onClear}>Clear</Button>
        <Button size="sm" onClick={onReview} loading={busy} disabled={disabled}><PackageCheck /> Preview and import</Button>
      </div>
    </div>
  );
}

function ImportSummaryDialog({ preview, busy, onClose, onConfirm }: { preview: Preview | null; busy: boolean; onClose: () => void; onConfirm: () => void }) {
  const sm = preview?.summary;
  return (
    <Dialog open={!!preview} onOpenChange={(open) => !open && onClose()}>
      <DialogContent wide>
        <DialogHeader>
          <DialogTitle>Import summary</DialogTitle>
          <DialogDescription>
            Review what will happen for this institution only. Courses are created as drafts; nothing is published or assigned automatically.
          </DialogDescription>
        </DialogHeader>
        {preview && sm && (
          <div className="space-y-3">
            {(preview.selection ?? []).some((c) => c.kind === "combined") && (
              <ul className="space-y-1 rounded-md border border-border bg-secondary/50 p-3 text-xs">
                {(preview.selection ?? []).filter((c) => c.kind === "combined").map((c) => (
                  <li key={c.key}>
                    <strong>{c.title}</strong> (combined) → {c.components.map((p) => `${p.title}: ${ACTION[p.action].label.toLowerCase()}`).join("; ")}
                  </li>
                ))}
              </ul>
            )}
            <ul className="divide-y divide-border rounded-md border border-border text-sm">
              {preview.datasets.map((r) => (
                <li key={r.key} className="flex flex-col gap-1 p-3 sm:flex-row sm:items-start sm:justify-between">
                  <div className="min-w-0 space-y-0.5">
                    <p className="font-medium">{r.title}{r.courseCode && <span className="text-muted-foreground"> ({r.courseCode})</span>}{r.version && <span className="text-muted-foreground"> · v{r.version}</span>}</p>
                    <p className="text-xs text-muted-foreground">
                      {r.counts ? `${r.counts.modules ?? 0} modules · ${r.counts.lessons ?? 0} lessons` : ""}{r.sizeBytes != null ? ` · ${formatSize(r.sizeBytes)}` : ""}
                      {r.sha256 ? ` · SHA-256 ${r.sha256.slice(0, 12)}…` : ""}
                    </p>
                    {VIA_LABEL(r.via) && <p className="text-xs text-muted-foreground">Included: {VIA_LABEL(r.via)}</p>}
                    {r.reason && <p className="text-xs text-muted-foreground">{r.reason}</p>}
                  </div>
                  <Badge variant={ACTION[r.action].variant} dot>{ACTION[r.action].label}</Badge>
                </li>
              ))}
            </ul>
            <p className="text-sm" aria-live="polite">
              {sm.willImport + sm.willRetry} of {sm.selected} selected will run
              {sm.willImport + sm.willRetry > 0 && ` (${sm.modules} modules, ${sm.lessons} lessons)`}
              {sm.alreadyImported > 0 && ` · ${sm.alreadyImported} already imported`}
              {sm.inProgress > 0 && ` · ${sm.inProgress} in progress`}
              {sm.unavailable > 0 && ` · ${sm.unavailable} unavailable`}.
            </p>
            {sm.unavailable > 0 && <p className="text-xs text-danger-text">Remove the unavailable datasets from the selection to continue.</p>}
          </div>
        )}
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button onClick={onConfirm} loading={busy} disabled={!sm?.canStart}>Start import</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

const RUN_KIND: Record<DatasetRun["kind"], string> = { import: "Import", retry: "Retry", update_copy: "Newer version as a separate course" };
const RUN_STATUS: Record<DatasetRun["status"], { label: string; variant: "success" | "danger" | "warning" | "neutral" }> = {
  queued: { label: "Queued", variant: "warning" }, processing: { label: "Processing", variant: "warning" },
  completed: { label: "Completed", variant: "success" }, failed: { label: "Failed", variant: "danger" }, cancelled: { label: "Cancelled", variant: "neutral" },
};

function ImportHistory({
  items, runs, historyAvailable, onReview, canManage, retrying, onRetry, onRetryAll, retryNotice, filterKey, onFilterKey,
}: {
  items: DatasetItem[]; runs: DatasetRun[]; historyAvailable: boolean; onReview: (key: string) => void; canManage: boolean; retrying: boolean;
  onRetry: (key: string) => void; onRetryAll?: () => void; retryNotice?: string | null; filterKey: string | null; onFilterKey: (k: string | null) => void;
}) {
  const when = (iso: string) => new Date(iso).toLocaleString();
  const [statusFilter, setStatusFilter] = React.useState("");
  const [detail, setDetail] = React.useState<DatasetItem | null>(null);
  const shown = items.filter((i) => (!statusFilter || i.status === statusFilter) && (!filterKey || i.key === filterKey));
  const latestRun = (key: string) => runs.filter((r) => r.key === key).sort((a, b) => b.queuedAt.localeCompare(a.queuedAt))[0];
  const detailRuns = detail ? runs.filter((r) => r.key === detail.key) : [];
  return (
    <section aria-label="Import history" className="space-y-3">
      <div className="flex flex-wrap items-center gap-2 rounded-md border border-border bg-card p-2">
        <Select aria-label="Filter by import status" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="h-8 w-auto min-w-36 py-0 text-xs">
          <option value="">All statuses</option>
          <option value="completed">Completed</option>
          <option value="processing">Processing</option>
          <option value="pending">Pending</option>
          <option value="failed">Failed</option>
        </Select>
        {filterKey && (
          <Button variant="outline" size="sm" onClick={() => onFilterKey(null)}>Dataset: {items.find((i) => i.key === filterKey)?.title ?? filterKey} ✕</Button>
        )}
        <span className="text-xs text-muted-foreground">{shown.length} of {items.length} imports</span>
        <div className="ml-auto flex items-center gap-2">
          <Link className="text-xs text-primary underline" to="/app/lms/courses">Create or manage courses</Link>
          {onRetryAll && <Button variant="outline" size="sm" onClick={onRetryAll} loading={retrying} disabled={!canManage}><RefreshCw /> Retry failed</Button>}
        </div>
      </div>
      {retryNotice && <p role="alert" className="rounded-md border border-danger/40 bg-danger-subtle p-2 text-xs text-danger-text">{retryNotice}</p>}
      <div className="overflow-x-auto rounded-md border border-border bg-card">
        <Table aria-label="Imported datasets">
          <TableHeader>
            <TableRow>
              <TableHead>Dataset</TableHead><TableHead>Import date</TableHead><TableHead>Version</TableHead><TableHead>Requested by</TableHead>
              <TableHead>Import status</TableHead><TableHead>Created course</TableHead><TableHead className="text-right">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {shown.length === 0 && <TableRow><TableCell colSpan={7} className="py-6 text-center text-sm text-muted-foreground">No imports match the filter.</TableCell></TableRow>}
            {shown.map((i) => {
              const run = latestRun(i.key);
              return (
                <TableRow key={i.id}>
                  <TableCell className="max-w-64">
                    <p className="font-medium">{i.title}</p>
                    {i.status === "failed" && i.errorMessage && <p className="text-xs text-danger-text">{i.errorMessage}{i.errorCode && ` (${i.errorCode})`}</p>}
                    {i.governanceRevoked && <Badge variant="danger" className="mt-1">Approval revoked</Badge>}
                  </TableCell>
                  <TableCell className="whitespace-nowrap text-sm">{when(i.createdAt)}</TableCell>
                  <TableCell className="text-sm">{i.datasetVersion ? `v${i.datasetVersion}` : "—"}</TableCell>
                  <TableCell className="font-mono text-xs" title={run?.requestedBy ? `User id ${run.requestedBy}` : undefined}>{run?.requestedBy ? `${run.requestedBy.slice(0, 8)}…` : "—"}</TableCell>
                  <TableCell>
                    <ItemStatus item={i} />
                    <div className="mt-1 w-28" role="progressbar" aria-label={`Progress of ${i.title}`} aria-valuemin={0} aria-valuemax={100} aria-valuenow={importProgress(i.status, i.importStatus)}>
                      <div className="h-1 overflow-hidden rounded-full bg-secondary">
                        <div className={`h-full rounded-full transition-[width] duration-500 ${i.status === "failed" ? "bg-danger" : i.status === "completed" ? "bg-success" : "bg-primary"}`} style={{ width: `${importProgress(i.status, i.importStatus)}%` }} />
                      </div>
                    </div>
                  </TableCell>
                  <TableCell className="text-sm">
                    {i.courseId ? (
                      <>
                        <Link className="text-primary underline" to={`/app/lms/courses/${i.courseId}/content`}>{i.courseCode ?? "Open course"}</Link>
                        {i.courseStatus && <span className="block text-xs text-muted-foreground">{i.courseStatus}</span>}
                      </>
                    ) : i.courseRemoved ? <span className="text-xs text-muted-foreground">Course removed</span> : "—"}
                  </TableCell>
                  <TableCell className="whitespace-nowrap text-right">
                    <Button variant="ghost" size="sm" onClick={() => setDetail(i)} aria-label={`Import details of ${i.title}`}>Details</Button>
                    {i.updateAvailable && i.status === "completed" && <Button size="sm" variant="outline" onClick={() => onReview(i.key)}>Review update</Button>}
                    {i.status === "failed" && i.retryable !== false && !i.governanceRevoked && (
                      <Button size="sm" variant="outline" onClick={() => onRetry(i.key)} disabled={!canManage} loading={retrying} aria-label={`Retry ${i.title}`}><RefreshCw /> Retry</Button>
                    )}
                  </TableCell>
                </TableRow>
              );
            })}
          </TableBody>
        </Table>
      </div>
      {!historyAvailable && (
        <p className="text-xs text-muted-foreground">Per-attempt history and version updates become available once the Dataset history database update has been applied.</p>
      )}
      <Dialog open={!!detail} onOpenChange={(o) => !o && setDetail(null)}>
        <DialogContent wide>
          <DialogHeader>
            <DialogTitle>{detail?.title ?? "Import details"}</DialogTitle>
            <DialogDescription>This institution's own import. A newer catalogue version never changes an imported course.</DialogDescription>
          </DialogHeader>
          {detail && (
            <div className="space-y-4 text-sm">
              <dl className="grid gap-4 sm:grid-cols-3">
                <InfoItem label="Status"><ItemStatus item={detail} /></InfoItem>
                <InfoItem label="Started">{when(detail.createdAt)}</InfoItem>
                <InfoItem label="Last update">{when(detail.updatedAt)}</InfoItem>
                <InfoItem label="Attempts">{detail.attempts}</InfoItem>
                <InfoItem label="Version">{detail.datasetVersion ?? "Not recorded"}</InfoItem>
                <InfoItem label="Package SHA-256"><span className="break-all font-mono text-xs">{detail.packageSha256}</span></InfoItem>
              </dl>
              {detail.status === "failed" && detail.errorMessage && <p className="text-danger-text">{detail.errorMessage}{detail.errorCode && ` (${detail.errorCode})`}</p>}
              {detail.governanceRevoked && (
                <p role="alert" className="text-xs text-danger-text">
                  {detail.status === "completed"
                    ? "The platform withdrew approval of this package after it was imported. Your course was not changed or removed; do not publish it until your platform administrator confirms what to do."
                    : "The platform withdrew approval of this package, so it cannot be imported. No course was created; ask your platform administrator."}
                </p>
              )}
              {detail.updateAvailable && detail.status === "completed" && <p className="text-xs text-info-text">A newer version is in the catalogue. Your course is unchanged.</p>}
              <div className="space-y-2">
                <h4 className="font-medium">Attempt history</h4>
                {!historyAvailable ? (
                  <p className="text-xs text-muted-foreground">Not available until the Dataset history database update has been applied.</p>
                ) : detailRuns.length === 0 ? (
                  <p className="text-xs text-muted-foreground">No attempts recorded yet.</p>
                ) : (
                  <ul className="divide-y divide-border rounded-md border border-border" aria-label="Attempt history">
                    {detailRuns.map((r) => (
                      <li key={r.id} className="flex flex-col gap-1 p-3 sm:flex-row sm:items-start sm:justify-between">
                        <div className="min-w-0 space-y-0.5">
                          <p className="font-medium">{RUN_KIND[r.kind]} <span className="text-muted-foreground">· attempt {r.attempt} · {r.datasetVersion ? `v${r.datasetVersion}` : "Version not recorded"}</span></p>
                          <p className="text-xs text-muted-foreground">
                            Queued {when(r.queuedAt)}{r.startedAt ? ` · started ${when(r.startedAt)}` : ""}
                            {r.finishedAt ? ` · finished ${when(r.finishedAt)}` : (r.status === "completed" || r.status === "failed" || r.status === "cancelled") ? " · Completion time not recorded" : ""}
                            {r.packageSizeBytes != null ? ` · ${formatSize(r.packageSizeBytes)}` : ""} · SHA-256 {r.packageSha256.slice(0, 12)}…
                            {r.courseCodeOverride ? ` · course code ${r.courseCodeOverride}` : ""}
                          </p>
                          {r.courseId && <Link className="text-xs text-primary underline" to={`/app/lms/courses/${r.courseId}/content`}>Open course</Link>}
                          {r.status === "failed" && r.errorMessage && <p className="text-xs text-danger-text">{r.errorMessage}{r.errorCode && ` (${r.errorCode})`}</p>}
                        </div>
                        <Badge variant={RUN_STATUS[r.status].variant} dot>{RUN_STATUS[r.status].label}</Badge>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>
    </section>
  );
}

function UpdateDialog({ datasetKey, canManage, onClose, onStarted }: { datasetKey: string | null; canManage: boolean; onClose: () => void; onStarted: (s: DatasetSetup) => void }) {
  const qc = useQueryClient();
  const review = useQuery({
    queryKey: ["dataset-setup", "update", datasetKey],
    enabled: !!datasetKey,
    queryFn: async () => (await api.get<UpdateReview>(`/dataset-setup/updates/${datasetKey}`)).data,
  });
  const d = review.data;
  const [code, setCode] = React.useState("");
  const [ack, setAck] = React.useState(false);
  const [busy, setBusy] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);
  React.useEffect(() => { setCode(d?.suggestedCourseCode ?? ""); setAck(false); setError(null); }, [d?.suggestedCourseCode, datasetKey]);

  async function start() {
    if (!d?.latest || !datasetKey) return;
    setBusy(true); setError(null);
    try {
      await api.post(`/dataset-setup/updates/${datasetKey}`, { confirm: true, expectedSha256: d.latest.sha256, courseCode: code.trim() || undefined });
      toast.success("Import of the newer version started as a separate draft course.");
      await qc.invalidateQueries({ queryKey: ["dataset-setup"] });
      const next = (await api.get<DatasetSetup>("/dataset-setup")).data;
      onStarted(next);
    } catch (err) { setError(errorMessage(err)); } finally { setBusy(false); }
  }

  const changes = d?.changes;
  const row = (label: string, c: ChangeSet) => (
    <li key={label}>{label}: <strong>{c.added.length}</strong> new, <strong>{c.removed.length}</strong> no longer in the package, {c.unchanged} unchanged</li>
  );
  return (
    <Dialog open={!!datasetKey} onOpenChange={(open) => !open && onClose()}>
      <DialogContent wide>
        <DialogHeader>
          <DialogTitle>{d ? `Newer version of ${d.title}` : "Newer version"}</DialogTitle>
          <DialogDescription>Review what changed. Importing it creates a separate draft course; your current course is never changed.</DialogDescription>
        </DialogHeader>
        {review.isLoading ? (
          <div className="space-y-3" aria-busy><Skeleton className="h-6 w-1/2" /><Skeleton className="h-32 w-full" /></div>
        ) : review.error ? (
          <ErrorState error={review.error} onRetry={() => review.refetch()} />
        ) : d && (
          <div className="space-y-4 text-sm">
            <div className="grid gap-3 sm:grid-cols-2">
              <div className="rounded-md border border-border p-3">
                <p className="text-xs uppercase tracking-wide text-muted-foreground">Your institution has</p>
                <p className="font-medium">{d.installed.version ? `Version ${d.installed.version}` : "Earlier version"}</p>
                <p className="text-xs text-muted-foreground">SHA-256 {d.installed.sha256.slice(0, 12)}…{d.installed.counts ? ` · ${d.installed.counts.modules ?? 0} modules · ${d.installed.counts.lessons ?? 0} lessons` : ""}</p>
                {d.installed.courseId && <Link className="text-xs text-primary underline" to={`/app/lms/courses/${d.installed.courseId}/content`}>Open {d.installed.courseCode}</Link>}
              </div>
              <div className="rounded-md border border-border p-3">
                <p className="text-xs uppercase tracking-wide text-muted-foreground">Catalogue now holds</p>
                {d.latest ? (
                  <>
                    <p className="font-medium">{d.latest.version ? `Version ${d.latest.version}` : "Newer version"}</p>
                    <p className="text-xs text-muted-foreground">SHA-256 {d.latest.sha256.slice(0, 12)}…{d.latest.counts ? ` · ${d.latest.counts.modules ?? 0} modules · ${d.latest.counts.lessons ?? 0} lessons` : ""}{d.latest.sizeBytes != null ? ` · ${formatSize(d.latest.sizeBytes)}` : ""}</p>
                  </>
                ) : <p className="text-xs text-muted-foreground">{d.message}</p>}
              </div>
            </div>
            {changes ? (
              <div className="space-y-1">
                <h4 className="font-medium">What changed</h4>
                <ul className="list-disc space-y-0.5 pl-5">
                  {row("Modules", changes.modules)}{row("Sections", changes.sections)}{row("Lessons", changes.lessons)}
                </ul>
                {changes.lessons.added.length > 0 && (
                  <p className="text-xs text-muted-foreground">New lessons: {changes.lessons.added.slice(0, 8).map((l) => l.title).join(", ")}{changes.lessons.added.length > 8 ? ", …" : ""}</p>
                )}
              </div>
            ) : d.latest ? <p className="text-xs text-muted-foreground">A detailed comparison is not available for this import.</p> : null}
            {d.alreadyImportedAsCopy && <p className="rounded-md border border-border bg-card p-2 text-xs">This version was already imported as a separate course (see the attempt history).</p>}
            {d.updateInProgress && <p className="rounded-md border border-border bg-card p-2 text-xs">An import of this version is already in progress.</p>}
            {d.canUpdate && (
              <div className="space-y-3 rounded-md border border-border p-3">
                <div className="space-y-1">
                  <label htmlFor="update-code" className="text-sm font-medium">Course code for the new course</label>
                  <Input id="update-code" value={code} maxLength={50} onChange={(e) => setCode(e.target.value)} disabled={!canManage} />
                  <p className="text-xs text-muted-foreground">Course codes are unique per institution, so the new course needs its own. If the code is taken you will be offered another.</p>
                </div>
                <label className="flex cursor-pointer items-start gap-2 text-xs">
                  <input type="checkbox" className="mt-0.5 size-4 accent-primary" checked={ack} onChange={(e) => setAck(e.target.checked)} disabled={!canManage} />
                  <span>{d.note}</span>
                </label>
                <InlineError message={error} />
              </div>
            )}
            {!canManage && d.canUpdate && <p className="text-xs text-muted-foreground">You can review this update but need course management access to import it.</p>}
          </div>
        )}
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Close</Button>
          <Button onClick={start} loading={busy} disabled={!canManage || !d?.canUpdate || !ack || !code.trim()}>Import as a separate draft course</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

function ManualUploads({ items, canManage, onChanged }: { items: DatasetItem[]; canManage: boolean; onChanged: () => void }) {
  const qc = useQueryClient();
  const defaultImportIds = React.useMemo(() => new Set(items.map((i) => i.importId).filter(Boolean) as string[]), [items]);
  const [fast, setFast] = React.useState(false);
  const list = useQuery({
    queryKey: ["import-packages"],
    queryFn: async () => (await api.get<ImportPackage[]>("/import-packages")).data,
    refetchInterval: fast ? 4000 : false,
  });
  const packages = (list.data ?? []).filter((p) => !defaultImportIds.has(p.id));
  React.useEffect(() => setFast(packages.some((p) => ["uploading", "validating", "importing"].includes(p.status))), [list.data]); // eslint-disable-line react-hooks/exhaustive-deps

  const fileRef = React.useRef<HTMLInputElement>(null);
  const [uploading, setUploading] = React.useState(false);
  const [working, setWorking] = React.useState<string | null>(null);
  const [error, setError] = React.useState<string | null>(null);
  const refresh = () => qc.invalidateQueries({ queryKey: ["import-packages"] });

  async function upload(file: File) {
    setUploading(true); setError(null);
    try {
      const { data: pkg } = await postBinary<ImportPackage>("/import-packages", file, { filename: file.name });
      await api.post(`/import-packages/${pkg.id}/validate`);
      toast.success("Package uploaded. Validation started.");
    } catch (err) { setError(errorMessage(err)); } finally {
      setUploading(false); if (fileRef.current) fileRef.current.value = ""; refresh();
    }
  }

  async function act(id: string, action: "validate" | "import" | "delete") {
    setWorking(id); setError(null);
    try {
      if (action === "delete") await api.del(`/import-packages/${id}`);
      else await api.post(`/import-packages/${id}/${action}`);
      if (action === "import") toast.success("Import started. The course is created as a draft.");
    } catch (err) { setError(errorMessage(err)); } finally { setWorking(null); refresh(); onChanged(); }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Your uploads</CardTitle>
        <CardDescription>
          Upload a course package (.zip). It is validated first; you then import it as a draft course. Nothing is published automatically.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="flex flex-wrap items-center gap-3">
          <input
            ref={fileRef} id="package-file" type="file" accept=".zip,application/zip" className="sr-only" disabled={!canManage || uploading}
            onChange={(e) => { const f = e.target.files?.[0]; if (f) void upload(f); }}
          />
          <Button asChild variant="outline" disabled={!canManage || uploading}>
            <label htmlFor="package-file" className="cursor-pointer">
              {uploading ? <Loader2 className="animate-spin" /> : <Upload />} {uploading ? "Uploading…" : "Upload package (.zip)"}
            </label>
          </Button>
          <span className="text-xs text-muted-foreground">Coding packages cannot be imported yet.</span>
        </div>
        <InlineError message={error} />
        {list.isLoading ? (
          <Skeleton className="h-16 w-full" />
        ) : list.error ? (
          <ErrorState error={list.error} onRetry={() => list.refetch()} />
        ) : packages.length === 0 ? (
          <p className="text-sm text-muted-foreground">No packages uploaded yet.</p>
        ) : (
          <ul className="divide-y divide-border rounded-md border border-border">
            {packages.map((p) => {
              const courseId = p.report?.import?.courseId ?? null;
              const hasImportAttempt = !!p.report?.import;
              const running = ["uploading", "validating", "importing"].includes(p.status);
              return (
                <li key={p.id} className="flex flex-col gap-2 p-3 sm:flex-row sm:items-center sm:justify-between">
                  <div className="flex min-w-0 items-start gap-3">
                    <FileArchive className="mt-0.5 size-5 shrink-0 text-muted-foreground" aria-hidden />
                    <div className="min-w-0 space-y-0.5">
                      <p className="truncate text-sm font-medium">{p.filename}</p>
                      <p className="text-xs text-muted-foreground">Institution upload · {formatSize(p.sizeBytes)} · {STAGE[p.status] ?? p.status}</p>
                      {p.status === "failed" && p.errorMessage && <p className="text-xs text-danger-text">{p.errorMessage}{p.errorCode && ` (${p.errorCode})`}</p>}
                      {p.status === "completed" && courseId && (
                        <Link className="text-xs text-primary underline" to={`/app/lms/courses/${courseId}/content`}>Open the imported course</Link>
                      )}
                    </div>
                  </div>
                  <div className="flex shrink-0 flex-wrap items-center gap-2">
                    {running && <Badge variant="warning" dot>{STAGE[p.status] ?? p.status}</Badge>}
                    {(p.status === "uploaded" || (p.status === "failed" && !hasImportAttempt)) && (
                      <Button size="sm" variant="outline" disabled={!canManage || working === p.id} onClick={() => act(p.id, "validate")}>Validate</Button>
                    )}
                    {(p.status === "ready" || (p.status === "failed" && hasImportAttempt)) && (
                      <Button size="sm" disabled={!canManage || working === p.id} onClick={() => act(p.id, "import")}>
                        {p.status === "failed" ? "Retry import" : "Import as draft"}
                      </Button>
                    )}
                    {!running && (
                      <Button size="icon" variant="ghost" aria-label={`Delete ${p.filename}`} disabled={!canManage || working === p.id} onClick={() => act(p.id, "delete")}>
                        <Trash2 />
                      </Button>
                    )}
                  </div>
                </li>
              );
            })}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}
