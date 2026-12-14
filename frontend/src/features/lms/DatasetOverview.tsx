import { AlertTriangle, ArrowRight, CheckCircle2, Clock3, Database, Layers, ListChecks, Loader2, RefreshCw } from "lucide-react";
import * as React from "react";
import { Link } from "react-router-dom";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { overviewStats, relativeTime, type OverviewInput } from "./datasetStats";

const GRADIENT = {
  backgroundImage:
    "radial-gradient(60rem 22rem at 100% -10%, color-mix(in oklab, var(--primary) 16%, transparent), transparent 60%), linear-gradient(135deg, color-mix(in oklab, var(--primary) 7%, var(--card)), var(--card) 55%)",
} as const;

interface StatProps { label: string; value: number; hint: string; icon: React.ReactNode; tone: "primary" | "info" | "success" | "warning" | "danger"; testId: string }
const TONE: Record<StatProps["tone"], string> = {
  primary: "bg-accent text-primary",
  info: "bg-info-subtle text-info-text",
  success: "bg-success-subtle text-success-text",
  warning: "bg-warning-subtle text-warning-text",
  danger: "bg-danger-subtle text-danger-text",
};

function Stat({ label, value, hint, icon, tone, testId }: StatProps) {
  return (
    <div data-testid={testId} className="group flex items-start gap-3 rounded-xl border border-border bg-card p-4 shadow-xs transition-shadow hover:shadow-sm">
      <span className={`grid size-10 shrink-0 place-items-center rounded-lg ${TONE[tone]}`} aria-hidden>{icon}</span>
      <div className="min-w-0">
        <p className="text-2xl font-semibold leading-none tabular-nums" aria-label={`${label}: ${value}`}>{value}</p>
        <p className="mt-1.5 text-sm font-medium">{label}</p>
        <p className="text-xs leading-snug text-muted-foreground">{hint}</p>
      </div>
    </div>
  );
}

export function OverviewSkeleton() {
  return (
    <div role="status" aria-busy="true" aria-label="Loading dataset setup" className="space-y-4">
      <Skeleton className="h-44 w-full rounded-2xl" />
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-5">
        {Array.from({ length: 5 }, (_, i) => <Skeleton key={i} className="h-24 rounded-xl" />)}
      </div>
      <Skeleton className="h-72 w-full rounded-xl" />
    </div>
  );
}

interface Props {
  input: OverviewInput;
  institution: string | null;
  statusLabel: string;
  statusVariant: "neutral" | "info" | "success" | "danger" | "warning";
  statusText: string;
  processing: boolean;
  selected: number;
  canManage: boolean;
  previewBusy: boolean;
  onReview: () => void;
  refreshedAt: number;
  onRefresh: () => void;
  refreshing: boolean;
}

/** Dashboard header of Dataset Setup. Every number comes from the Dataset Setup response; nothing is invented. */
export function DatasetOverview(p: Props) {
  const s = overviewStats(p.input);
  const [now, setNow] = React.useState(() => Date.now());
  React.useEffect(() => { const t = setInterval(() => setNow(Date.now()), 30000); return () => clearInterval(t); }, []);
  return (
    <section aria-label="Dataset setup overview" className="space-y-4">
      <div className="relative overflow-hidden rounded-2xl border border-border p-5 shadow-xs sm:p-7" style={GRADIENT}>
        <div className="flex flex-col gap-5 lg:flex-row lg:items-start lg:justify-between">
          <div className="max-w-2xl space-y-3">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1.5 rounded-full border border-border bg-card/80 px-2.5 py-1 text-xs font-medium text-muted-foreground backdrop-blur">
                <Database className="size-3.5 text-primary" aria-hidden /> Content library
              </span>
              {p.institution && (
                <span className="inline-flex items-center gap-1.5 rounded-full border border-border bg-card/80 px-2.5 py-1 text-xs font-medium backdrop-blur" data-testid="overview-institution">
                  {p.institution}
                </span>
              )}
            </div>
            <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">Dataset setup</h1>
            <p className="text-sm leading-relaxed text-muted-foreground sm:text-base">
              Decide how this institution's Courses and Coding content is populated. Saving a choice imports nothing; processing starts only when you ask for it.
            </p>
            <div role="status" className="flex flex-wrap items-center gap-x-3 gap-y-2 text-sm">
              <Badge variant={p.statusVariant} dot>{p.statusLabel}</Badge>
              <span className="inline-flex items-center gap-1.5 text-muted-foreground">
                {p.processing ? <Loader2 className="size-3.5 animate-spin text-primary" aria-hidden /> : s.available > 0 ? <CheckCircle2 className="size-3.5 text-success" aria-hidden /> : <AlertTriangle className="size-3.5 text-warning" aria-hidden />}
                {s.available > 0 ? `${s.available} ${s.available === 1 ? "dataset" : "datasets"} ready to import` : "No import-ready datasets right now"}
              </span>
              <span className="inline-flex items-center gap-1.5 text-muted-foreground" data-testid="overview-sync">
                <Clock3 className="size-3.5" aria-hidden />
                {s.lastActivity ? `Last import activity ${relativeTime(s.lastActivity, now)}` : "No import activity yet"} · catalogue refreshed {relativeTime(new Date(p.refreshedAt).toISOString(), now)}
              </span>
            </div>
            <p className="text-sm text-muted-foreground">{p.statusText}</p>
          </div>
          <div className="flex shrink-0 flex-wrap items-center gap-2 lg:flex-col lg:items-stretch">
            <Button onClick={p.onReview} loading={p.previewBusy} disabled={!p.canManage || p.processing || p.selected === 0}>
              <ListChecks /> {p.selected > 0 ? `Preview import (${p.selected})` : "Select datasets to import"}
            </Button>
            <Button variant="outline" asChild>
              <Link to="/app/lms/courses">Continue to Courses <ArrowRight /></Link>
            </Button>
            <Button variant="ghost" size="sm" onClick={p.onRefresh} loading={p.refreshing} aria-label="Refresh dataset setup">
              <RefreshCw /> Refresh
            </Button>
          </div>
        </div>
      </div>

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-5" aria-label="Dataset summary">
        <Stat testId="stat-available" label="Available" value={s.available} hint="Import-ready in the shared catalogue" icon={<Layers className="size-5" />} tone="primary" />
        <Stat testId="stat-selected" label="Selected" value={p.selected} hint="Chosen for the next import" icon={<ListChecks className="size-5" />} tone="info" />
        <Stat testId="stat-imported" label="Imported" value={s.imported} hint="Draft courses created here" icon={<CheckCircle2 className="size-5" />} tone="success" />
        <Stat testId="stat-pending" label="Pending" value={s.pending} hint="Queued or being processed" icon={<Clock3 className="size-5" />} tone="warning" />
        <Stat testId="stat-failed" label="Failed" value={s.failed} hint={s.failed > 0 ? "Review and retry below" : "Nothing needs attention"} icon={<AlertTriangle className="size-5" />} tone="danger" />
      </div>
    </section>
  );
}
