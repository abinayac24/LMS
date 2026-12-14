import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, BookOpen, CheckCircle2, CircleDashed, Clock, FileArchive, Info, Loader2, XCircle } from "lucide-react";
import * as React from "react";
import { Link } from "react-router-dom";
import { EmptyState, ErrorState } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { api } from "@/lib/api";
import { MoodleUploadSection, useMoodleStatus } from "./MoodleUploadSection";
import { CatalogDetailDialog, formatSize, type CatalogEntry, type CatalogPickProps } from "./DatasetCatalogPanel";
import {
  STAGE_STATE, governanceOf, isIncomplete, isMoodlePackage, moodleHeadline, moodlePipeline, moodleSummary, type PipelineStage, type StageState,
} from "./governance";

const STAGE_ICON: Record<StageState, React.ReactNode> = {
  done: <CheckCircle2 className="size-4 text-success" aria-hidden />,
  pending: <Clock className="size-4 text-warning" aria-hidden />,
  blocked: <XCircle className="size-4 text-danger" aria-hidden />,
  active: <Loader2 className="size-4 animate-spin text-info" aria-hidden />,
  waiting: <CircleDashed className="size-4 text-muted-foreground" aria-hidden />,
};

function Stages({ stages }: { stages: PipelineStage[] }) {
  const done = stages.filter((s) => s.state === "done").length;
  return (
    <details className="group rounded-md border border-border">
      <summary className="flex cursor-pointer flex-wrap items-center gap-2 px-3 py-2 text-sm font-medium">
        Progress: {done} of {stages.length} steps done
        <span className="text-xs font-normal text-muted-foreground group-open:hidden">Show every step</span>
      </summary>
      <ol className="space-y-3 border-t border-border p-3">
        {stages.map((s, n) => (
          <li key={s.id} className="flex items-start gap-3">
            <span className="mt-0.5">{STAGE_ICON[s.state]}</span>
            <div className="min-w-0 space-y-0.5">
              <p className="flex flex-wrap items-center gap-x-2 gap-y-1 text-sm">
                <span className="font-medium">{n + 1}. {s.label}</span>
                <Badge variant={STAGE_STATE[s.state].variant}>{STAGE_STATE[s.state].label}</Badge>
              </p>
              <p className="text-xs text-muted-foreground">Done by: {s.actor}</p>
              <p className="break-words text-xs">{s.detail}</p>
            </div>
          </li>
        ))}
      </ol>
    </details>
  );
}

/**
 * Moodle course backups inside Dataset Setup. It reads the shared catalogue (GET /dataset-catalog) and shows the
 * packages whose recorded source is a converted Moodle backup, with the real state of every check. It adds no
 * import path: selecting a package uses the same selection as the catalogue, and the server refuses to import
 * anything the platform has not approved. Uploading is governed by the server D6 policy gate (see MoodleUploadSection).
 */
export function MoodleImportPanel({ pick }: { pick?: CatalogPickProps }) {
  const [selected, setSelected] = React.useState<string | null>(null);
  const catalog = useQuery({
    queryKey: ["dataset-catalog", "moodle"],
    queryFn: async () => api.get<CatalogEntry[]>("/dataset-catalog", { domain: "courses" }),
  });
  const rows = (catalog.data?.data ?? []).filter((e) => isMoodlePackage(e));
  const summary = moodleSummary(rows);
  const status = useMoodleStatus().availability;

  return (
    <Card id="moodle-import">
      <CardHeader>
        <CardTitle className="flex items-center gap-2"><FileArchive className="size-5 text-primary" aria-hidden /> Moodle course backups
          <Badge variant={status.variant} dot className="ml-1 font-normal" data-testid="moodle-header-status">{status.label}</Badge>
        </CardTitle>
        <CardDescription>
          Courses that began as a Moodle backup (.mbz) and were converted to an AgnoHire course package. They are listed apart from
          native AgnoHire packages and go through extra checks before they can be imported.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div role="note" className="flex items-start gap-2 rounded-md border border-info/40 bg-info-subtle p-3 text-sm text-info-text">
          <Info className="mt-0.5 size-4 shrink-0" aria-hidden />
          <span>
            Each backup is checked by the server, then its rights, privacy, unsupported activities and malware scan are approved by a
            platform reviewer. Only an approved package can be imported, and importing creates a <strong>draft</strong> course for your
            institution; nothing is published automatically.
          </span>
        </div>
        <MoodleUploadSection />

        {catalog.isLoading ? (
          <div className="space-y-3" aria-busy>
            <Skeleton className="h-24 w-full" />
          </div>
        ) : catalog.error ? (
          <ErrorState error={catalog.error} onRetry={() => catalog.refetch()} />
        ) : rows.length === 0 ? (
          <EmptyState
            title="No Moodle course backups are listed yet"
            description="None has been converted and registered by the platform. Native AgnoHire packages are in the catalogue below."
          />
        ) : (
          <>
            <ul className="flex flex-wrap gap-2 text-xs" aria-label="Moodle packages by status">
              <li><Badge variant="neutral">{summary.total} listed</Badge></li>
              <li><Badge variant="success">{summary.ready} ready</Badge></li>
              <li><Badge variant="warning">{summary.waiting} waiting for platform review</Badge></li>
              <li><Badge variant="danger">{summary.blocked} blocked</Badge></li>
              <li><Badge variant="success">{summary.imported} imported as draft</Badge></li>
            </ul>
            <ul className="space-y-3">
              {rows.map((e) => {
                const head = moodleHeadline(e);
                const g = governanceOf(e);
                const importable = e.importReady && e.institution?.status !== "imported";
                const blockedNow = !e.importReady && e.institution?.status !== "imported";
                return (
                  <li key={e.key} data-testid="moodle-package" data-dataset-key={e.key} className="space-y-3 rounded-lg border border-border bg-card p-4">
                    <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                      <div className="min-w-0 space-y-2">
                        <div className="flex flex-wrap items-baseline gap-x-2 gap-y-1">
                          <h3 className="text-base font-semibold">{e.title}</h3>
                          {e.courseCode && <span className="text-sm text-muted-foreground">{e.courseCode}</span>}
                          {e.version && <Badge variant="outline">v{e.version}</Badge>}
                        </div>
                        {e.description && <p className="line-clamp-2 text-sm text-muted-foreground">{e.description}</p>}
                        <div className="flex flex-wrap items-center gap-1.5">
                          <Badge variant="info">Moodle backup</Badge>
                          <Badge variant={head.variant} dot title={head.explanation}>{head.label}</Badge>
                          {isIncomplete(g) && <Badge variant="warning" title="Some source content was not converted. It is not shown to learners.">Incomplete conversion</Badge>}
                        </div>
                        <p className="text-xs text-muted-foreground">
                          {e.counts ? `${e.counts.modules} modules · ${e.counts.lessons} lessons` : ""}
                          {e.sizeBytes != null ? ` · ${formatSize(e.sizeBytes)}` : ""}
                        </p>
                        {!blockedNow && <p className="text-xs">{head.explanation}</p>}
                      </div>
                      <div className="flex shrink-0 flex-col items-stretch gap-2 sm:items-end">
                        <Button variant="outline" size="sm" onClick={() => setSelected(e.key)} aria-label={`Details of ${e.title}`}>
                          <BookOpen /> Details
                        </Button>
                        {pick && importable && (
                          <Button
                            size="sm" variant={pick.picked.includes(e.key) ? "default" : "secondary"}
                            disabled={!pick.canPick || ["queued", "processing"].includes(e.institution?.status ?? "")}
                            aria-pressed={pick.picked.includes(e.key)} aria-label={`Select ${e.title} for import`}
                            onClick={() => pick.onToggle(e.key)}
                          >
                            {pick.picked.includes(e.key) ? "Selected for import" : "Select for import"}
                          </Button>
                        )}
                        {e.institution?.status === "imported" && (
                          <Button asChild variant="secondary" size="sm"><Link to="/app/lms/courses">Review draft course</Link></Button>
                        )}
                      </div>
                    </div>
                    {blockedNow && (
                      <div className="space-y-2 rounded-md border border-warning/40 bg-warning-subtle p-3 text-xs" role="status">
                        <p className="flex items-start gap-2 font-medium">
                          <AlertTriangle className="mt-0.5 size-3.5 shrink-0" aria-hidden />
                          <span>Import blocked. Review the blocking reason below.</span>
                        </p>
                        <p>{head.explanation}</p>
                        {e.problems.length > 0 && (
                          <ul className="space-y-0.5 text-danger-text">
                            {e.problems.map((p) => <li key={p.code}>{p.message}</li>)}
                          </ul>
                        )}
                      </div>
                    )}
                    {pick && !pick.canPick && pick.hint && importable && (
                      <p className="flex items-start gap-2 text-xs text-muted-foreground" role="note">
                        <Info className="mt-0.5 size-3.5 shrink-0" aria-hidden /> {pick.hint}
                      </p>
                    )}
                    <Stages stages={moodlePipeline(e)} />
                  </li>
                );
              })}
            </ul>
          </>
        )}
      </CardContent>
      <CatalogDetailDialog datasetKey={selected} onClose={() => setSelected(null)} />
    </Card>
  );
}
