import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, BookOpen, CheckCircle2, Loader2, PackageCheck, ShieldCheck, SlidersHorizontal } from "lucide-react";
import * as React from "react";
import { Link } from "react-router-dom";
import { SearchBox } from "@/components/app/Common";
import { EmptyState, ErrorState } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Select } from "@/components/ui/form-controls";
import { Skeleton } from "@/components/ui/skeleton";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { api } from "@/lib/api";
import { SORTS, sortEntries, type CatalogSort } from "./datasetStats";
import {
  GATE_STATE, GOVERNANCE_STATUS, blockedExplanation, cardBadges, gateRows, governanceOf, isIncomplete, isMoodlePackage, sourceLabel,
  type BadgeVariant, type Governance,
} from "./governance";

type InstitutionStatus = "not_imported" | "queued" | "processing" | "imported" | "failed" | "partial";

interface InstitutionState {
  status: InstitutionStatus; itemId?: string | null; errorCode?: string | null; errorMessage?: string | null;
  courseId?: string | null; courseCode?: string | null; courseTitle?: string | null; courseRemoved?: boolean;
  updateAvailable?: boolean; updatedAt?: string | null;
  components?: { key: string; title: string; status: Exclude<InstitutionStatus, "partial"> }[] | null;
}
export interface CatalogEntry {
  key: string; domain: string; title: string; courseCode: string | null; description: string | null; subject: string | null;
  level: string | null; tags: string[]; version: string | null; formatVersion: string | null; duration: string | null;
  sizeBytes: number | null; availability: "available" | "unavailable"; importReady: boolean;
  checksum: { status: "verified" | "mismatch" | "missing" | "invalid" | "not_checked"; sha256: string | null };
  validation: { status: "valid" | "invalid" | "not_checked"; checks: string; issues: { code: string; message: string; path: string | null }[] };
  problems: { code: string; message: string }[];
  counts: { modules: number; sections: number; lessons: number; fileResources: number; linkResources: number } | null;
  contentTypes: { key: string; label: string; count: number }[];
  institution: InstitutionState | null;
  category?: string | null; provider?: string; providerLabel?: string | null; kind?: "dataset" | "combined"; domains?: string[];
  capabilities?: string[]; dependencies?: string[]; providerCapabilities?: string[]; importSupported?: boolean;
  components?: { key: string; title: string; version: string | null; declaredVersion: string | null; available: boolean }[];
  /** externally sourced packages only (rights, scan, privacy and unsupported-content review) */
  source?: { type: string; reference: string } | null;
  governance?: Governance | null;
}
interface CatalogDetail extends CatalogEntry {
  summary: string | null; filename: string | null; generator: string | null; exportedAt: string | null; objectives: string[];
  outline: { title: string; sections: number; lessons: number }[];
  versions: { version: string | null; filename: string; current: boolean; sizeBytes: number | null; sha256: string | null }[];
}
interface CatalogMeta {
  total?: number; catalogTotal?: number; importReady?: number; unavailable?: number; subjects?: string[]; levels?: string[];
  institutionStateAvailable?: boolean; categories?: string[]; kinds?: string[]; combined?: number;
  message?: string | null;
}

export const formatSize = (n: number | null) => (n == null ? "" : n >= 1048576 ? `${(n / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(n / 1024))} KB`);

const INSTITUTION: Record<InstitutionStatus, { label: string; variant: BadgeVariant }> = {
  not_imported: { label: "Not imported", variant: "neutral" },
  queued: { label: "Queued for import", variant: "warning" },
  processing: { label: "Importing", variant: "warning" },
  imported: { label: "Imported (draft)", variant: "success" },
  failed: { label: "Import failed", variant: "danger" },
  partial: { label: "Partly imported", variant: "warning" },
};
const CHECKSUM: Record<CatalogEntry["checksum"]["status"], { label: string; variant: BadgeVariant }> = {
  verified: { label: "Checksum verified", variant: "success" },
  mismatch: { label: "Checksum mismatch", variant: "danger" },
  missing: { label: "Checksum missing", variant: "warning" },
  invalid: { label: "Checksum file invalid", variant: "warning" },
  not_checked: { label: "Checksum not checked", variant: "neutral" },
};
const VALIDATION: Record<CatalogEntry["validation"]["status"], { label: string; variant: BadgeVariant }> = {
  valid: { label: "Package valid", variant: "success" },
  invalid: { label: "Package invalid", variant: "danger" },
  not_checked: { label: "Not validated", variant: "neutral" },
};

export function EntryBadges({ e }: { e: CatalogEntry }) {
  const inst = e.institution ? INSTITUTION[e.institution.status] : null;
  return (
    <div className="flex flex-wrap items-center gap-1.5">
      {e.kind === "combined" && <Badge variant="primary">Combined · {e.components?.length ?? 0} datasets</Badge>}
      {isMoodlePackage(e) ? <Badge variant="info" title="Converted from a Moodle course backup. Its source, rights, malware scan and unsupported content were reviewed by the platform.">Moodle backup</Badge> : !governanceOf(e).required && (!e.provider || e.provider === "native_course") ? <Badge variant="neutral" title="Written by the platform for AgnoHire">Native package</Badge> : null}
      {e.provider && e.provider !== "native_course" && <Badge variant="outline">{e.providerLabel ?? e.provider}</Badge>}
      {e.category && <Badge variant="neutral">{e.category}</Badge>}
      {e.importReady ? <Badge variant="success" dot>Available</Badge> : <Badge variant="danger" dot>Unavailable</Badge>}
      {e.kind !== "combined" && <Badge variant={VALIDATION[e.validation.status].variant}>{VALIDATION[e.validation.status].label}</Badge>}
      {inst && <Badge variant={inst.variant} dot>{inst.label}</Badge>}
      {e.institution?.updateAvailable && <Badge variant="info">Newer package in catalogue</Badge>}
      {cardBadges(governanceOf(e)).map((b) => <Badge key={b.label} variant={b.variant} title={b.title}>{b.label}</Badge>)}
    </div>
  );
}

/** Source, rights, scan, privacy and unsupported-content review of an externally sourced package. */
function GovernanceSection({ e }: { e: CatalogEntry }) {
  const g = governanceOf(e);
  if (!g.required) return null;
  const status = GOVERNANCE_STATUS[g.status];
  const blocked = blockedExplanation(g);
  return (
    <section className="space-y-2" aria-label="Source and governance">
      <h4 className="flex items-center gap-2 font-medium"><ShieldCheck className="size-4 text-primary" aria-hidden /> Source and governance</h4>
      <div className="flex flex-wrap gap-1.5">
        <Badge variant={status.variant} dot>{status.label}</Badge>
        {isIncomplete(g) && <Badge variant="warning">Incomplete conversion</Badge>}
      </div>
      {blocked && (
        <p className="flex items-start gap-2 rounded-md border border-warning/40 bg-warning-subtle p-2 text-xs" role="status">
          <AlertTriangle className="mt-0.5 size-3.5 shrink-0" aria-hidden /> <span>{blocked} This package is listed for information and cannot be selected for import.</span>
        </p>
      )}
      <dl className="grid gap-3 sm:grid-cols-2">
        <Fact label="Source">{g.source ? `${sourceLabel(g.source.type)}${g.source.reference ? ` · ${g.source.reference}` : ""}` : "Not recorded"}</Fact>
        <Fact label="Rights holder">{g.rights?.rightsHolder ?? "Not recorded"}</Fact>
        <Fact label="Licence">{g.rights?.licence ?? "Not recorded"}</Fact>
        <Fact label="Written permission reference">{g.rights?.grantReference ?? "Not recorded"}</Fact>
        <Fact label="Malware scan (server)">
          {g.serverScan && g.serverScan.status !== "missing"
            ? `${g.serverScan.status}${g.serverScan.scanner ? ` · ${g.serverScan.scanner} ${g.serverScan.scannerVersion ?? ""}`.trimEnd() : ""}${g.serverScan.filesScanned != null ? ` · ${g.serverScan.filesScanned} file(s)` : ""}${g.serverScan.scannedAt ? ` · ${g.serverScan.scannedAt}` : ""}`
            : "The server has not scanned this package"}
        </Fact>
        <Fact label="Malware scan (review record)">
          {g.malware && g.malware.status !== "missing"
            ? `${g.malware.status}${g.malware.scanner ? ` · ${g.malware.scanner} ${g.malware.scannerVersion ?? ""}`.trimEnd() : ""}`
            : "No scan recorded"}
        </Fact>
        <Fact label="Privacy review">
          {g.privacy ? `${g.privacy.status} · ${g.privacy.unresolved ?? 0} of ${g.privacy.findings ?? 0} flagged item(s) unresolved` : "Not recorded"}
          {g.privacy?.emailOptOut ? " · e-mail redaction was switched off" : ""}
        </Fact>
        <Fact label="Unsupported activities detected by conversion">
          {g.conversion ? `${g.conversion.unsupported ?? 0} unsupported (${g.conversion.converted ?? 0} converted, ${g.conversion.partial ?? 0} partly converted)` : "Not recorded"}
        </Fact>
        <Fact label="Unsupported items needing a reviewer decision">
          {g.unsupported ? `${g.unsupported.total} item(s): ${g.unsupported.accepted} accepted, ${g.unsupported.pending} awaiting a decision, ${g.unsupported.blocking} blocking` : "None recorded"}
          <span className="mt-0.5 block text-xs text-muted-foreground">Counted separately from the activities detected by conversion, so the two numbers can differ.</span>
        </Fact>
        <Fact label="Authorised approval">
          {g.approval && g.approval.status !== "none"
            ? `${g.approval.status}${g.approval.reviewer ? ` · ${g.approval.reviewer}` : ""}${g.approval.decidedAt ? ` · ${g.approval.decidedAt}` : ""}${g.approval.reason ? ` — ${g.approval.reason}` : ""}`
            : "No authorised reviewer has approved this package"}
        </Fact>
        <Fact label="Reviewer named in the record (not verified)">{g.review?.reviewer ?? "Not reviewed"}</Fact>
      </dl>
      <ul className="flex flex-wrap gap-1.5" aria-label="Review checks">
        {gateRows(g).map((r) => (
          <li key={r.gate}><Badge variant={GATE_STATE[r.state].variant}>{r.label}: {GATE_STATE[r.state].label}</Badge></li>
        ))}
      </ul>
      {(g.errors ?? []).length > 0 && !g.approved && (
        <ul className="space-y-0.5 rounded-md border border-border p-2 text-xs text-muted-foreground">
          {(g.errors ?? []).slice(0, 12).map((x, n) => <li key={`${x.code}-${n}`}><span className="font-mono">{x.code}</span> — {x.message}</li>)}
        </ul>
      )}
      <p className="text-xs text-muted-foreground">
        The approval is bound to this exact package file and review record. It counts only when an authenticated platform reviewer recorded it; the reviewer name written inside the review file is not trusted.
      </p>
    </section>
  );
}

function Fact({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="space-y-0.5">
      <dt className="text-xs uppercase tracking-wide text-muted-foreground">{label}</dt>
      <dd className="text-sm">{children}</dd>
    </div>
  );
}

/** Optional bridge to the import list on Dataset Setup: the same selection state, no new import path. */
export interface CatalogPickProps {
  picked: string[];
  onToggle: (key: string) => void;
  /** false while Default datasets are not chosen / saved, a job is running, or the user cannot manage */
  canPick: boolean;
  hint?: string;
  /** "Import selected": opens the existing import summary */
  onReview?: () => void;
  reviewBusy?: boolean;
  reviewDisabled?: boolean;
  /** jumps to the Import history tab filtered to a dataset */
  onHistory?: (key: string) => void;
}
const PAGE_SIZE = 10;

export function DatasetCatalogPanel({ pick }: { pick?: CatalogPickProps } = {}) {
  const [q, setQ] = React.useState("");
  const [subject, setSubject] = React.useState("");
  const [level, setLevel] = React.useState("");
  const [availability, setAvailability] = React.useState("");
  const [status, setStatus] = React.useState("");
  const [category, setCategory] = React.useState("");
  const [kind, setKind] = React.useState("");
  const [domain, setDomain] = React.useState("courses");
  const [selected, setSelected] = React.useState<string | null>(null);
  const [sort, setSort] = React.useState<CatalogSort["key"]>("title");
  const [advanced, setAdvanced] = React.useState(false);
  const [page, setPage] = React.useState(1);

  const catalog = useQuery({
    queryKey: ["dataset-catalog", { q, subject, level, availability, status, category, kind, domain }],
    queryFn: async () =>
      api.get<CatalogEntry[]>("/dataset-catalog", {
        domain,
        q: q || undefined, subject: subject || undefined, level: level || undefined,
        availability: availability || undefined, institutionStatus: status || undefined,
        category: category || undefined, kind: kind || undefined,
      }),
    placeholderData: (previous) => previous,
  });
  const rows = sortEntries(catalog.data?.data ?? [], sort);
  const meta = (catalog.data?.meta ?? {}) as CatalogMeta;
  const filtered = !!(q || subject || level || availability || status || category || kind);
  const clear = () => { setQ(""); setSubject(""); setLevel(""); setAvailability(""); setStatus(""); setCategory(""); setKind(""); };
  const advancedCount = [level, kind, domain !== "courses" ? domain : "", sort !== "title" ? sort : ""].filter(Boolean).length;
  const pages = Math.max(1, Math.ceil(rows.length / PAGE_SIZE));
  const current = Math.min(page, pages);
  const visible = rows.slice((current - 1) * PAGE_SIZE, current * PAGE_SIZE);
  React.useEffect(() => setPage(1), [q, subject, level, availability, status, category, kind, domain, sort]);
  const selectable = (e: CatalogEntry) => !!pick && domain === "courses" && e.importReady && e.institution?.status !== "imported";
  const compact = "h-8 w-auto min-w-32 py-0 text-xs";

  return (
    <section aria-label="Dataset catalogue" className="space-y-3">
      <div className="flex flex-wrap items-center gap-2 rounded-md border border-border bg-card p-2" role="search">
        <SearchBox value={q} onChange={setQ} placeholder="Search by name, code or subject" />
        {(meta.categories ?? []).length > 0 && (
          <Select aria-label="Category" value={category} onChange={(e) => setCategory(e.target.value)} className={compact}>
            <option value="">All categories</option>
            {(meta.categories ?? []).map((s) => <option key={s} value={s}>{s}</option>)}
          </Select>
        )}
        <Select aria-label="Subject" value={subject} onChange={(e) => setSubject(e.target.value)} className={compact}>
          <option value="">All subjects</option>
          {(meta.subjects ?? []).map((s) => <option key={s} value={s}>{s}</option>)}
        </Select>
        <Select aria-label="Availability" value={availability} onChange={(e) => setAvailability(e.target.value)} className={compact}>
          <option value="">Any availability</option>
          <option value="available">Available</option>
          <option value="unavailable">Unavailable</option>
        </Select>
        {meta.institutionStateAvailable !== false && (
          <Select aria-label="In your institution" value={status} onChange={(e) => setStatus(e.target.value)} className={compact}>
            <option value="">Any import status</option>
            <option value="not_imported">Not imported</option>
            <option value="imported">Imported</option>
            <option value="queued">Queued</option>
            <option value="processing">Importing</option>
            <option value="partial">Partly imported</option>
            <option value="failed">Failed</option>
          </Select>
        )}
        <Button variant="outline" size="sm" onClick={() => setAdvanced((v) => !v)} aria-expanded={advanced} aria-controls="catalogue-advanced">
          <SlidersHorizontal /> Advanced filters{advancedCount > 0 ? ` (${advancedCount})` : ""}
        </Button>
        {filtered && <Button variant="ghost" size="sm" onClick={clear}>Reset</Button>}
        <div className="ml-auto flex items-center gap-2">
          {pick && (
            <>
              <span className="text-xs text-muted-foreground" aria-live="polite" data-testid="catalogue-selection-count">{pick.picked.length} selected</span>
              <Button size="sm" onClick={pick.onReview} loading={pick.reviewBusy} disabled={pick.picked.length === 0 || pick.reviewDisabled}>
                <PackageCheck /> Import selected
              </Button>
            </>
          )}
        </div>
      </div>
      {advanced && (
        <div id="catalogue-advanced" className="flex flex-wrap items-center gap-3 rounded-md border border-border bg-secondary/40 p-2 text-xs text-muted-foreground">
          <label className="flex items-center gap-2">Domain
            <Select aria-label="Domain" value={domain} onChange={(e) => { setDomain(e.target.value); setCategory(""); setSubject(""); setLevel(""); }} className={compact}>
              <option value="courses">Courses</option>
              <option value="coding">Coding</option>
            </Select>
          </label>
          <label className="flex items-center gap-2">Level
            <Select aria-label="Level" value={level} onChange={(e) => setLevel(e.target.value)} className={compact}>
              <option value="">All levels</option>
              {(meta.levels ?? []).map((s) => <option key={s} value={s}>{s}</option>)}
            </Select>
          </label>
          <label className="flex items-center gap-2">Type
            <Select aria-label="Type" value={kind} onChange={(e) => setKind(e.target.value)} className={compact}>
              <option value="">All types</option>
              <option value="dataset">Individual</option>
              <option value="combined">Combined</option>
            </Select>
          </label>
          <label className="flex items-center gap-2">Sort by
            <Select aria-label="Sort by" value={sort} onChange={(e) => setSort(e.target.value as CatalogSort["key"])} className={compact}>
              {SORTS.map((o) => <option key={o.key} value={o.key}>{o.label}</option>)}
            </Select>
          </label>
        </div>
      )}
      {meta.institutionStateAvailable === false && (
        <p className="flex items-start gap-2 text-xs text-muted-foreground">
          <AlertTriangle className="mt-0.5 size-3.5 shrink-0 text-warning" aria-hidden />
          What this institution has imported cannot be shown yet: the Dataset Setup database update has not been applied.
        </p>
      )}

      {catalog.isLoading ? (
        <div className="space-y-2" aria-busy><Skeleton className="h-10 w-full" /><Skeleton className="h-10 w-full" /><Skeleton className="h-10 w-full" /></div>
      ) : catalog.error ? (
        <ErrorState error={catalog.error} onRetry={() => catalog.refetch()} />
      ) : rows.length === 0 ? (
        <EmptyState
          title={filtered ? "No datasets match your search" : "The catalogue is empty"}
          description={filtered ? "Try different words or clear the filters." : (meta.message ?? "No dataset packages are registered on the server yet.")}
          action={filtered ? <Button variant="outline" size="sm" onClick={clear}>Clear filters</Button> : undefined}
        />
      ) : (
        <>
          <div className="overflow-x-auto rounded-md border border-border bg-card">
            <Table aria-label="Datasets">
              <TableHeader>
                <TableRow>
                  <TableHead className="w-10"><span className="sr-only">Select</span></TableHead>
                  <TableHead>Dataset</TableHead>
                  <TableHead>Subject</TableHead>
                  <TableHead>Level</TableHead>
                  <TableHead>Modules / Lessons</TableHead>
                  <TableHead>Availability</TableHead>
                  <TableHead>Institution status</TableHead>
                  <TableHead className="text-right">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {visible.map((e) => {
                  const isPicked = !!pick?.picked.includes(e.key);
                  const inst = e.institution ? INSTITUTION[e.institution.status] : null;
                  const canSelect = selectable(e);
                  const busyState = ["queued", "processing"].includes(e.institution?.status ?? "");
                  return (
                    <TableRow key={e.key} data-testid="dataset-card" data-picked={isPicked} data-state={isPicked ? "selected" : undefined} className={isPicked ? "bg-accent/50" : undefined}>
                      <TableCell>
                        {canSelect && (
                          <input
                            type="checkbox" className="size-4 accent-primary" checked={isPicked}
                            disabled={!pick?.canPick || busyState} aria-label={`Select ${e.title} for import`}
                            onChange={() => pick?.onToggle(e.key)}
                          />
                        )}
                      </TableCell>
                      <TableCell className="max-w-72">
                        <button type="button" className="text-left font-medium text-primary hover:underline focus-visible:outline-2 focus-visible:outline-ring" onClick={() => setSelected(e.key)}>
                          {e.title}
                        </button>
                        <p className="text-xs text-muted-foreground">
                          {[e.courseCode, e.version && `v${e.version}`, e.kind === "combined" && `combined · ${e.components?.length ?? 0} datasets`, isMoodlePackage(e) && "Moodle backup"].filter(Boolean).join(" · ") || "—"}
                        </p>
                      </TableCell>
                      <TableCell className="text-sm">{e.subject ?? "—"}</TableCell>
                      <TableCell className="text-sm">{e.level ?? "—"}</TableCell>
                      <TableCell className="whitespace-nowrap text-sm tabular-nums">
                        {e.counts ? `${e.counts.modules} / ${e.counts.lessons}` : "—"}
                        {e.sizeBytes != null && <span className="block text-xs text-muted-foreground">{formatSize(e.sizeBytes)}</span>}
                      </TableCell>
                      <TableCell>
                        <Badge variant={e.importReady ? "success" : "danger"} dot title={e.problems.map((p) => p.message).join(" ") || undefined}>{e.importReady ? "Available" : "Unavailable"}</Badge>
                        {!e.importReady && e.problems[0] && <p className="mt-0.5 max-w-56 text-xs text-danger-text">{e.problems[0].message}</p>}
                      </TableCell>
                      <TableCell>
                        {inst ? <Badge variant={inst.variant} dot>{inst.label}</Badge> : <span className="text-xs text-muted-foreground">—</span>}
                        {e.institution?.updateAvailable && <p className="mt-0.5 text-xs text-info-text">Newer package in catalogue</p>}
                      </TableCell>
                      <TableCell className="whitespace-nowrap text-right">
                        <Button variant="ghost" size="sm" onClick={() => setSelected(e.key)} aria-label={`Details of ${e.title}`}><BookOpen /> Details</Button>
                        {canSelect && (
                          <Button
                            size="sm" variant={isPicked ? "default" : "outline"} disabled={!pick?.canPick || busyState}
                            aria-pressed={isPicked} aria-label={`${isPicked ? "Deselect" : "Select"} ${e.title} for import`} onClick={() => pick?.onToggle(e.key)}
                          >
                            {isPicked ? "Selected" : "Select"}
                          </Button>
                        )}
                      </TableCell>
                    </TableRow>
                  );
                })}
              </TableBody>
            </Table>
          </div>
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-muted-foreground">
            <p aria-live="polite">
              {rows.length} of {meta.catalogTotal ?? rows.length} datasets · {meta.importReady ?? 0} ready to import
              {(meta.unavailable ?? 0) > 0 && ` · ${meta.unavailable} unavailable`}
              {pick && !pick.canPick && pick.hint && domain === "courses" && rows.some((r) => r.importReady) && ` · ${pick.hint}`}
            </p>
            {pages > 1 && (
              <div className="flex items-center gap-2">
                <Button variant="outline" size="sm" onClick={() => setPage(current - 1)} disabled={current <= 1}>Previous</Button>
                <span>Page {current} of {pages}</span>
                <Button variant="outline" size="sm" onClick={() => setPage(current + 1)} disabled={current >= pages}>Next</Button>
              </div>
            )}
          </div>
        </>
      )}
      <p className="text-xs text-muted-foreground">
        Available in the catalogue does not mean imported: browsing changes nothing, and an import creates draft courses that belong only to this institution.
      </p>
      <CatalogDetailDialog
        datasetKey={selected} onClose={() => setSelected(null)}
        actions={(e) => (
          <>
            {pick && selectable(e) && (
              <Button size="sm" variant={pick.picked.includes(e.key) ? "default" : "outline"} disabled={!pick.canPick || ["queued", "processing"].includes(e.institution?.status ?? "")} onClick={() => pick.onToggle(e.key)}>
                <PackageCheck /> {pick.picked.includes(e.key) ? "Selected for import" : "Select for import"}
              </Button>
            )}
            {pick?.onHistory && e.institution && e.institution.status !== "not_imported" && (
              <Button size="sm" variant="ghost" onClick={() => { setSelected(null); pick.onHistory?.(e.key); }}>View import history</Button>
            )}
          </>
        )}
      />
    </section>
  );
}

export function CatalogDetailDialog({ datasetKey, onClose, actions }: { datasetKey: string | null; onClose: () => void; actions?: (e: CatalogEntry) => React.ReactNode }) {
  const detail = useQuery({
    queryKey: ["dataset-catalog", "detail", datasetKey],
    enabled: !!datasetKey,
    queryFn: async () => (await api.get<CatalogDetail>(`/dataset-catalog/${datasetKey}`)).data,
  });
  const d = detail.data;
  const imported = d?.institution?.status === "imported";
  // The course's status is not part of the catalogue response; the Dataset Setup state already holds it
  // (same query key as the page, so normally served from cache). Read-only, and only asked for once imported.
  const setupState = useQuery({
    queryKey: ["dataset-setup"],
    enabled: !!datasetKey && imported,
    queryFn: async () => (await api.get<{ items: { key: string; courseStatus: string | null }[] }>("/dataset-setup")).data,
  });
  const courseStatus = setupState.data?.items.find((i) => i.key === datasetKey)?.courseStatus ?? null;
  return (
    <Dialog open={!!datasetKey} onOpenChange={(open) => !open && onClose()}>
      <DialogContent wide>
        <DialogHeader>
          <DialogTitle>{d?.title ?? "Dataset details"}</DialogTitle>
          <DialogDescription>
            {d ? (
              [d.courseCode, d.version && `Version ${d.version}`, d.subject, d.level].filter(Boolean).join(" · ")
            ) : detail.error ? (
              "The details could not be loaded."
            ) : (
              <span className="inline-flex items-center gap-2" role="status">
                <Loader2 className="size-3.5 animate-spin" aria-hidden /> Loading dataset details…
              </span>
            )}
          </DialogDescription>
        </DialogHeader>
        {detail.isLoading ? (
          <div className="space-y-5" aria-busy>
            <div className="flex gap-2"><Skeleton className="h-5 w-20" /><Skeleton className="h-5 w-24" /><Skeleton className="h-5 w-28" /></div>
            <Skeleton className="h-12 w-full" />
            <div className="space-y-2"><Skeleton className="h-4 w-24" /><Skeleton className="h-4 w-full" /><Skeleton className="h-4 w-5/6" /></div>
            <div className="grid grid-cols-5 gap-3"><Skeleton className="h-10" /><Skeleton className="h-10" /><Skeleton className="h-10" /><Skeleton className="h-10" /><Skeleton className="h-10" /></div>
            <Skeleton className="h-32 w-full" />
          </div>
        ) : detail.error ? (
          <ErrorState error={detail.error} onRetry={() => detail.refetch()} />
        ) : d ? (
          <div className="space-y-5 text-sm">
            <div className="grid gap-x-6 gap-y-4 border-b border-border pb-4 sm:grid-cols-2 lg:grid-cols-3" data-testid="dataset-detail-grid">
              <section aria-label="General information" className="space-y-2">
                <h4 className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">General information</h4>
                <dl className="space-y-1.5">
                  <Fact label="Dataset">{d.title}</Fact>
                  <Fact label="Code">{d.courseCode ?? "—"}</Fact>
                  <Fact label="Subject / Category">{[d.subject, d.category].filter(Boolean).join(" · ") || "—"}</Fact>
                  <Fact label="Level / Version">{[d.level, d.version && `v${d.version}`].filter(Boolean).join(" · ") || "—"}</Fact>
                  <Fact label="Provider">{d.providerLabel ?? d.provider ?? "—"}{isMoodlePackage(d) ? " · Moodle backup" : ""}</Fact>
                </dl>
              </section>
              <section aria-label="Content information" className="space-y-2">
                <h4 className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">Content information</h4>
                <dl className="space-y-1.5">
                  <Fact label="Modules / Sections / Lessons">{d.counts ? `${d.counts.modules} / ${d.counts.sections} / ${d.counts.lessons}` : "—"}</Fact>
                  <Fact label="Included resources">{d.counts ? `${d.counts.fileResources} files · ${d.counts.linkResources} links` : "—"}</Fact>
                  <Fact label="Package size">{d.sizeBytes != null ? formatSize(d.sizeBytes) : "—"}</Fact>
                  <Fact label="Estimated duration">{d.duration ?? "—"}</Fact>
                </dl>
              </section>
              <section aria-label="Validation" className="space-y-2">
                <h4 className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">Validation</h4>
                <dl className="space-y-1.5">
                  {d.kind !== "combined" && <Fact label="Package validation"><Badge variant={VALIDATION[d.validation.status].variant}>{VALIDATION[d.validation.status].label}</Badge></Fact>}
                  <Fact label="Availability"><Badge variant={d.importReady ? "success" : "danger"} dot>{d.importReady ? "Available" : "Unavailable"}</Badge></Fact>
                  <Fact label="Institution import status">{d.institution ? <Badge variant={INSTITUTION[d.institution.status].variant} dot>{INSTITUTION[d.institution.status].label}</Badge> : "—"}</Fact>
                  {d.institution?.updateAvailable && <Fact label="Update"><Badge variant="info">Newer package in catalogue</Badge></Fact>}
                </dl>
              </section>
            </div>
            {actions && <div className="flex flex-wrap items-center gap-2" data-testid="dataset-detail-actions">{actions(d)}</div>}
            {!imported && !d.importReady && <p className="text-xs text-muted-foreground">This dataset cannot be imported while it is unavailable.</p>}

            {d.institution && d.institution.status !== "not_imported" && (
              <section className="space-y-1">
                <h4 className="font-medium">In your institution</h4>
                {imported ? (
                  <dl className="grid gap-3 sm:grid-cols-3">
                    <Fact label="Status"><Badge variant="success" dot>Imported</Badge></Fact>
                    <Fact label="Course">
                      {d.institution.courseCode ?? "—"}{d.institution.courseTitle ? ` — ${d.institution.courseTitle}` : ""}
                    </Fact>
                    <Fact label="Course status">
                      {courseStatus ? <span className="capitalize">{courseStatus}</span> : setupState.isLoading ? "Checking…" : "—"}
                    </Fact>
                  </dl>
                ) : (
                  <p className="text-muted-foreground">
                    {INSTITUTION[d.institution.status].label}
                    {d.institution.status === "failed" && d.institution.errorMessage ? `: ${d.institution.errorMessage}` : ""}
                  </p>
                )}
                {d.institution.courseId && (
                  <Link className="text-primary underline" to={`/app/lms/courses/${d.institution.courseId}/content`}>
                    Open {d.institution.courseCode ?? "course"}{d.institution.courseTitle ? ` — ${d.institution.courseTitle}` : ""}
                  </Link>
                )}
                {d.institution.courseRemoved && <p className="text-muted-foreground">The imported course no longer exists.</p>}
                {d.institution.updateAvailable && (
                  <p className="text-muted-foreground">The catalogue now holds a different package than the one imported. Nothing is re-imported automatically.</p>
                )}
              </section>
            )}

            {d.importSupported === false && (
              <p className="text-xs text-muted-foreground">
                The platform has no working importer for this {d.kind === "combined" ? "combination" : "provider"} yet, so it is listed for information only.
              </p>
            )}

            {d.kind === "combined" && (
              <section className="space-y-2">
                <h4 className="font-medium">Included datasets</h4>
                <p className="text-xs text-muted-foreground">
                  A combined dataset has no package of its own: choosing it imports each dataset below once. A dataset already
                  imported into your institution, or shared with another combined dataset, is not imported again.
                </p>
                <ul className="divide-y divide-border rounded-md border border-border">
                  {(d.components ?? []).map((c) => {
                    const st = d.institution?.components?.find((x) => x.key === c.key)?.status;
                    return (
                      <li key={c.key} className="flex flex-wrap items-center justify-between gap-2 px-3 py-1.5">
                        <span>
                          {c.title}
                          {(c.version ?? c.declaredVersion) && <span className="text-muted-foreground"> · v{c.version ?? c.declaredVersion}</span>}
                        </span>
                        <span className="flex items-center gap-1.5">
                          {!c.available && <Badge variant="danger" dot>Unavailable</Badge>}
                          {st && <Badge variant={INSTITUTION[st].variant} dot>{INSTITUTION[st].label}</Badge>}
                        </span>
                      </li>
                    );
                  })}
                </ul>
              </section>
            )}

            {(d.dependencies ?? []).length > 0 && (
              <section className="space-y-1">
                <h4 className="font-medium">Requires</h4>
                <p className="text-xs text-muted-foreground">These datasets are added automatically, before this one.</p>
                <div className="flex flex-wrap gap-1.5">{(d.dependencies ?? []).map((k) => <Badge key={k} variant="outline">{k}</Badge>)}</div>
              </section>
            )}

            {(d.description || d.summary) && (
              <section className="space-y-1">
                <h4 className="font-medium">About</h4>
                {d.summary && <p>{d.summary}</p>}
                {d.description && <p className="whitespace-pre-line text-muted-foreground">{d.description}</p>}
              </section>
            )}

            {(d.objectives ?? []).length > 0 && (
              <section className="space-y-1">
                <h4 className="font-medium">Learning objectives</h4>
                <ul className="list-disc space-y-0.5 pl-5 text-muted-foreground">{d.objectives.map((o) => <li key={o}>{o}</li>)}</ul>
              </section>
            )}

            {d.contentTypes && d.contentTypes.length > 0 && (
              <div className="flex flex-wrap gap-1.5">
                {d.contentTypes.map((c) => <Badge key={c.key} variant="outline">{c.label} · {c.count}</Badge>)}
              </div>
            )}

            {(d.outline ?? []).length > 0 && (
              <section className="space-y-1">
                <h4 className="font-medium">Course outline</h4>
                <ol className="divide-y divide-border rounded-md border border-border">
                  {d.outline.map((m, i) => (
                    <li key={`${i}-${m.title}`} className="flex items-center justify-between gap-3 px-3 py-1.5">
                      <span>{m.title}</span>
                      <span className="shrink-0 text-xs text-muted-foreground">{m.sections} sections · {m.lessons} lessons</span>
                    </li>
                  ))}
                </ol>
              </section>
            )}

            <GovernanceSection e={d} />

            {d.kind !== "combined" && (
            <section className="space-y-2">
              <h4 className="flex items-center gap-2 font-medium"><ShieldCheck className="size-4 text-primary" aria-hidden /> Package integrity</h4>
              <div className="flex flex-wrap gap-1.5">
                <Badge variant={CHECKSUM[d.checksum.status].variant}>{CHECKSUM[d.checksum.status].label}</Badge>
                <Badge variant={VALIDATION[d.validation.status].variant}>{VALIDATION[d.validation.status].label}</Badge>
              </div>
              <dl className="grid gap-3 sm:grid-cols-2">
                <Fact label="Package file">{d.filename ?? "—"}{d.sizeBytes != null && ` (${formatSize(d.sizeBytes)})`}</Fact>
                <Fact label="Package format">{d.formatVersion ?? "—"}{d.generator && ` · ${d.generator}`}</Fact>
                <div className="sm:col-span-2"><Fact label="SHA-256"><span className="break-all font-mono text-xs">{d.checksum.sha256 ?? "—"}</span></Fact></div>
              </dl>
              <p className="text-xs text-muted-foreground">{d.validation.checks}. Each file is checked again when it is imported.</p>
              {d.problems.length > 0 && (
                <ul className="space-y-0.5 text-danger-text">{d.problems.map((p) => <li key={p.code}>{p.message}</li>)}</ul>
              )}
              {d.validation.issues.length > 0 && (
                <ul className="space-y-0.5 rounded-md border border-danger/30 bg-danger-subtle p-2 text-xs text-danger-text">
                  {d.validation.issues.map((i, n) => <li key={n}><span className="font-mono">{i.code}</span> — {i.message}{i.path && ` (${i.path})`}</li>)}
                </ul>
              )}
            </section>
            )}

            {(d.versions ?? []).length > 0 && (
              <section className="space-y-1">
                <h4 className="font-medium">Package versions</h4>
                <ul className="divide-y divide-border rounded-md border border-border">
                  {d.versions.map((v) => (
                    <li key={v.filename} className="flex items-center justify-between gap-3 px-3 py-1.5">
                      <span>{v.version ? `Version ${v.version}` : v.filename}</span>
                      <span className="flex items-center gap-2 text-xs text-muted-foreground">
                        {formatSize(v.sizeBytes)}
                        {v.current ? <Badge variant="success" dot><CheckCircle2 className="size-3" aria-hidden /> Current</Badge> : <Badge variant="neutral">Older</Badge>}
                      </span>
                    </li>
                  ))}
                </ul>
              </section>
            )}
            {d.importReady && (
              <p className="flex items-center gap-2 text-xs text-muted-foreground">
                <PackageCheck className="size-3.5 text-success" aria-hidden /> Import-ready: checksum verified and package validated.
              </p>
            )}
          </div>
        ) : null}
      </DialogContent>
    </Dialog>
  );
}
