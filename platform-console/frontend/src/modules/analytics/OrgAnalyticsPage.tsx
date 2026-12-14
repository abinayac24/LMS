// One organization's analytics: plan, license and admin contact, growth and activity, resource
// usage against the plan limits, and the user / module breakdown. Needs `analytics.view`; the CSV
// needs `analytics.export`. The server enforces both again.
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { CalendarDays, Check, Copy, Download, Info, Lock, Printer } from "lucide-react";
import { useState } from "react";
import { Link, useParams, useSearchParams } from "react-router";

import {
  downloadOrganizationAnalyticsCsv,
  getOrganizationAnalytics,
  type AnalyticsRange,
  type OrganizationAnalytics,
} from "@/api/platform";
import { useAuth } from "@/auth/AuthProvider";
import { can } from "@/auth/permissions";
import { DonutChart } from "@/components/shared/charts/DonutChart";
import { LimitBars } from "@/components/shared/charts/LimitBars";
import { LineChart } from "@/components/shared/charts/LineChart";
import { ErrorState, LoadingState } from "@/components/shared/States";
import { Button } from "@/components/ui/button";
import { Badge, Card } from "@/components/ui/primitives";
import { bucketLabel, formatCount, parseRange } from "@/modules/analytics/format";
import { RangeSwitch } from "@/modules/analytics/RangeSwitch";
import { AuditPage } from "@/modules/audit/AuditPage";
import { STATUS_LABEL, STATUS_TONE } from "@/modules/licenses/status";

function save(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

// "01 Dec 2026, 10:00"
function dateTime(value: string | null): string {
  if (!value) {
    return "—";
  }
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return "—";
  }
  return date.toLocaleString(undefined, {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  });
}

export function OrgAnalyticsPage() {
  const { orgId = "" } = useParams();
  const [params, setParams] = useSearchParams();
  const range = parseRange(params.get("range"));
  const { permissions } = useAuth();
  const canExport = can(permissions, "analytics.export");
  const canViewAudit = can(permissions, "audit_event.view_all");
  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState(false);

  const query = useQuery({
    queryKey: ["platform", "analytics", "organization", orgId, range],
    queryFn: () => getOrganizationAnalytics(orgId, range),
    placeholderData: keepPreviousData,
    enabled: orgId !== "",
  });

  function setRange(next: AnalyticsRange) {
    setParams(next === "all" ? {} : { range: next }, { replace: true });
  }

  async function exportCsv() {
    setExporting(true);
    setExportError(false);
    try {
      save(await downloadOrganizationAnalyticsCsv(orgId, range), `usage-${orgId}-${range}.csv`);
    } catch {
      setExportError(true);
    } finally {
      setExporting(false);
    }
  }

  const data = query.data;
  return (
    <div className="space-y-6">
      <nav aria-label="Organization breadcrumb" className="text-sm text-muted-foreground">
        <Link to="/analytics" className="hover:text-foreground">
          Organizations
        </Link>
        {data ? <span> / {data.organization.name}</span> : null}
      </nav>
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <h1 className="text-2xl font-semibold">
          {data ? `${data.organization.name} — Analytics` : "Organization analytics"}
        </h1>
        <div className="flex flex-wrap gap-2">
          <RangeSwitch value={range} onChange={setRange} />
          {canExport ? (
            <>
              <Button
                variant="outline"
                onClick={() => void exportCsv()}
                disabled={exporting}
                className="print:hidden"
              >
                <Download className="size-4" aria-hidden="true" />
                {exporting ? "Exporting…" : "Export CSV"}
              </Button>
              <Button variant="outline" onClick={() => window.print()} className="print:hidden">
                <Printer className="size-4" aria-hidden="true" />
                Export PDF
              </Button>
            </>
          ) : null}
        </div>
      </div>
      {exportError ? (
        <p role="alert" className="text-sm text-danger">
          The export could not be created. Try again.
        </p>
      ) : null}
      {query.isPending ? (
        <LoadingState label="Loading analytics" />
      ) : query.isError && !data ? (
        <ErrorState error={query.error} onRetry={() => void query.refetch()} />
      ) : data ? (
        <>
          <PlanCard data={data} />
          <div className="grid gap-4 xl:grid-cols-3">
            <ActivityCard data={data} />
            <UsageCard data={data} />
            <BreakdownCard data={data} />
          </div>
          {canViewAudit ? (
            <section aria-labelledby="org-audit-heading" className="print:hidden">
              <AuditPage
                organizationId={orgId}
                description={`Every recorded change for ${data.organization.name}: plan and license changes, invoices and payments, requests and profile edits. Entries cannot be edited or deleted.`}
              />
            </section>
          ) : null}
        </>
      ) : null}
    </div>
  );
}

// ------------------------------------------------------------------ plan, license, contact

function CopyKey({ shown, full }: { shown: string; full: string | null }) {
  const [copied, setCopied] = useState(false);
  async function copy() {
    if (!full) {
      return;
    }
    try {
      await navigator.clipboard.writeText(full);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1500);
    } catch {
      setCopied(false);
    }
  }
  return (
    <span className="flex items-center gap-2">
      <code className="font-mono text-sm">{shown}</code>
      {full ? (
        <button
          type="button"
          onClick={() => void copy()}
          aria-label="Copy license key"
          className="rounded p-1 text-muted-foreground hover:text-foreground focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none print:hidden"
        >
          {copied ? (
            <Check className="size-4 text-success" aria-hidden="true" />
          ) : (
            <Copy className="size-4" aria-hidden="true" />
          )}
        </button>
      ) : null}
    </span>
  );
}

function initials(name: string | null): string {
  const parts = (name ?? "").trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) {
    return "?";
  }
  return parts
    .slice(0, 2)
    .map((p) => p.charAt(0).toUpperCase())
    .join("");
}

// How much of the plan term has passed, 0-100; null when the dates are unknown.
function termProgress(start: string | null, end: string | null): number | null {
  if (!start || !end) {
    return null;
  }
  const from = new Date(start).getTime();
  const to = new Date(end).getTime();
  if (Number.isNaN(from) || Number.isNaN(to) || to <= from) {
    return null;
  }
  return Math.min(100, Math.max(0, Math.round(((Date.now() - from) / (to - from)) * 100)));
}

function Tile({
  title,
  children,
  className = "",
}: {
  title: string;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div className={`min-w-0 rounded-lg border border-border bg-muted/30 p-4 ${className}`}>
      <p className="mb-3 text-xs font-medium tracking-wide text-muted-foreground uppercase">
        {title}
      </p>
      {children}
    </div>
  );
}

function TermStep({ label, value }: { label: string; value: string | null }) {
  return (
    <li className="min-w-0">
      <p className="text-xs text-muted-foreground">{label}</p>
      <p className="mt-0.5 flex items-center gap-1.5 text-sm font-medium tabular-nums">
        <CalendarDays className="size-4 text-muted-foreground" aria-hidden="true" />
        {dateTime(value)}
      </p>
    </li>
  );
}

function PlanCard({ data }: { data: OrganizationAnalytics }) {
  const { plan, license, admin_contact: contact, modules } = data;
  const progress = termProgress(plan.plan_start, plan.plan_end);
  return (
    <Card className="p-5 break-inside-avoid">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0">
          <h2 className="flex items-center gap-2 text-sm font-semibold">
            Plan, License &amp; Admin Contact
            <Info
              className="size-4 text-muted-foreground"
              aria-label="Plan and licence come from the console; counts come from the institution"
            />
          </h2>
          <div className="mt-3 flex flex-wrap items-center gap-3">
            <span className="text-2xl font-semibold">{plan.plan_name ?? "No plan"}</span>
            {license.status ? (
              <Badge tone={STATUS_TONE[license.status]}>{STATUS_LABEL[license.status]}</Badge>
            ) : (
              <Badge tone="neutral">No license</Badge>
            )}
          </div>
        </div>
        <div className="rounded-lg border border-border bg-muted/30 px-4 py-3">
          <p className="text-xs text-muted-foreground">License key</p>
          <div className="mt-1">
            {license.key_masked ? (
              <CopyKey shown={license.key_masked} full={license.key} />
            ) : (
              <span className="text-sm text-muted-foreground">No license yet</span>
            )}
          </div>
        </div>
      </div>

      <div className="mt-5 rounded-lg border border-border bg-muted/30 p-4">
        <p className="mb-3 text-xs font-medium tracking-wide text-muted-foreground uppercase">
          Plan term
        </p>
        <ol className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <TermStep label="Plan start" value={plan.plan_start} />
          <TermStep label="Plan end" value={plan.plan_end} />
          <TermStep label="Grace start" value={plan.grace_start} />
          <TermStep label="Grace end" value={plan.grace_end} />
        </ol>
        {progress !== null ? (
          <div className="mt-4 flex items-center gap-3">
            <div
              className="h-1.5 flex-1 overflow-hidden rounded-full bg-muted"
              role="progressbar"
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={progress}
              aria-label="Plan term used"
            >
              <div className="h-full rounded-full bg-primary" style={{ width: `${progress}%` }} />
            </div>
            <span className="text-xs text-muted-foreground tabular-nums">{progress}% used</span>
          </div>
        ) : null}
      </div>

      <div className="mt-4 grid gap-4 lg:grid-cols-3">
        <Tile title="Admin contact">
          <div className="flex items-center gap-3">
            <span
              className="flex size-11 shrink-0 items-center justify-center rounded-full bg-primary text-sm font-semibold text-primary-foreground"
              aria-hidden="true"
            >
              {initials(contact.name)}
            </span>
            <div className="min-w-0">
              <p className="truncate text-base font-semibold">{contact.name ?? "Not set"}</p>
              <p className="truncate text-sm text-muted-foreground">{contact.email ?? "—"}</p>
              <p className="text-sm text-muted-foreground">{contact.phone ?? "—"}</p>
            </div>
          </div>
        </Tile>

        <Tile title="Enabled modules" className="lg:col-span-2">
          <div className="mb-3 flex items-center gap-2">
            <span className="text-2xl font-semibold tabular-nums">{modules.enabled_count}</span>
            <span className="text-sm text-muted-foreground">of {modules.total_count} enabled</span>
          </div>
          <ul className="flex flex-wrap gap-1.5">
            {modules.enabled.map((m) => (
              <li key={m.key}>
                <Badge tone="success" className="gap-1">
                  <Check className="size-3" aria-hidden="true" />
                  {m.name}
                </Badge>
              </li>
            ))}
            {modules.locked.map((m) => (
              <li key={m.key}>
                <Badge tone="neutral" className="gap-1">
                  <Lock className="size-3" aria-hidden="true" />
                  {m.name}
                  <span className="sr-only"> (locked)</span>
                </Badge>
              </li>
            ))}
          </ul>
        </Tile>
      </div>
    </Card>
  );
}

// ------------------------------------------------------------------ the three cards

function Panel({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <Card className="p-4 break-inside-avoid">
      <h2 className="mb-3 text-sm font-semibold">{title}</h2>
      {children}
    </Card>
  );
}

function ActivityCard({ data }: { data: OrganizationAnalytics }) {
  return (
    <Panel title="Student, Staff & Login Activity Growth">
      <LineChart
        labels={data.buckets.map((b) => bucketLabel(b, data.bucket))}
        series={[
          {
            label: "Students",
            values: data.charts.students,
            stroke: "stroke-chart-1",
            swatch: "bg-chart-1",
          },
          {
            label: "Staff",
            values: data.charts.staff,
            stroke: "stroke-chart-3",
            swatch: "bg-chart-3",
          },
          {
            label: "Logins",
            values: data.charts.logins,
            stroke: "stroke-chart-2",
            swatch: "bg-chart-2",
          },
        ]}
        summary="Active students and staff, and distinct sign-ins, over time"
      />
      <p className="mt-2 text-xs text-muted-foreground">
        Logins count distinct people who signed in during each period.
      </p>
    </Panel>
  );
}

function UsageCard({ data }: { data: OrganizationAnalytics }) {
  return (
    <Panel title="Resource Usage vs Plan Limits">
      {data.usage.length === 0 ? (
        <p className="py-8 text-center text-sm text-muted-foreground">
          This organization has no plan limits to measure.
        </p>
      ) : (
        <LimitBars
          rows={data.usage.map((u) => ({
            key: u.key,
            name: u.name,
            used: u.used,
            limit: u.limit,
            unit: u.unit ?? "count",
            status: u.status,
            percent: u.percent,
          }))}
        />
      )}
    </Panel>
  );
}

function BreakdownCard({ data }: { data: OrganizationAnalytics }) {
  const { breakdown, modules } = data;
  const slices = [
    {
      label: "Students",
      value: breakdown.students,
      stroke: "stroke-chart-1",
      swatch: "bg-chart-1",
    },
    {
      label: "Faculty",
      value: breakdown.faculty,
      stroke: "stroke-chart-2",
      swatch: "bg-chart-2",
    },
    {
      label: "Trainers",
      value: breakdown.trainers,
      stroke: "stroke-chart-3",
      swatch: "bg-chart-3",
    },
    {
      label: "Other staff",
      value: breakdown.other_staff,
      stroke: "stroke-chart-4",
      swatch: "bg-chart-4",
    },
  ];
  const enabledPct =
    modules.total_count > 0 ? Math.round((modules.enabled_count / modules.total_count) * 100) : 0;
  return (
    <Panel title="User Breakdown & Module Distribution">
      <DonutChart
        slices={slices}
        summary={`${formatCount(data.total_active_users)} active users: ${slices
          .map((s) => `${s.label} ${s.value}`)
          .join(", ")}`}
        centre={
          <span>
            <span className="block text-lg">{formatCount(data.total_active_users)}</span>
            <span className="block text-[10px] font-normal text-muted-foreground">
              Total Active Users
            </span>
          </span>
        }
      />
      <div className="mt-4 border-t border-border pt-3">
        <div className="mb-1 flex items-center justify-between text-xs text-muted-foreground">
          <span>Modules enabled</span>
          <span className="tabular-nums">
            {modules.enabled_count} of {modules.total_count} ({enabledPct}%)
          </span>
        </div>
        <div
          className="h-2 overflow-hidden rounded-full bg-muted"
          role="progressbar"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={enabledPct}
          aria-label="Modules enabled"
        >
          <div className="h-full rounded-full bg-success" style={{ width: `${enabledPct}%` }} />
        </div>
      </div>
    </Panel>
  );
}
