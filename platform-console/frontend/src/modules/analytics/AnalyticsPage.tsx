// Usage & Analytics: platform-wide adoption, capacity and revenue. Viewing needs `analytics.view`,
// the CSV needs `analytics.export`; the server enforces both again.
//
// "All Time" shows cumulative totals. A window (7d / 30d / 90d / 1y) shows what is NEW in that
// period with the % change against the previous period. Active Licenses is always the current
// count. Revenue is shown per currency (never a mixed total).
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import {
  BadgeCheck,
  BookOpen,
  Building2,
  Download,
  GraduationCap,
  HardDrive,
  Landmark,
  Printer,
  Search,
  SlidersHorizontal,
  TrendingDown,
  TrendingUp,
  UserCog,
  Wallet,
  type LucideIcon,
} from "lucide-react";
import { useState } from "react";
import { Link, useSearchParams } from "react-router";

import {
  downloadAnalyticsCsv,
  getPlatformAnalytics,
  type AnalyticsCapacityItem,
  type AnalyticsOrgRow,
  type AnalyticsRange,
  type LimitStatus,
  type PlatformAnalytics,
} from "@/api/platform";
import { useAuth } from "@/auth/AuthProvider";
import { can } from "@/auth/permissions";
import { BarChart } from "@/components/shared/charts/BarChart";
import { LineChart } from "@/components/shared/charts/LineChart";
import { PageHeader } from "@/components/shared/PageHeader";
import { EmptyState, ErrorState, LoadingState } from "@/components/shared/States";
import { Button, buttonVariants } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Badge,
  Card,
  NativeSelect,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/primitives";
import {
  RANGE_WORDS,
  bucketLabel,
  formatChange,
  formatCount,
  formatMoney,
  formatStorage,
  parseRange,
} from "@/modules/analytics/format";
import { RangeSwitch } from "@/modules/analytics/RangeSwitch";
import { STATUS_LABEL, STATUS_TONE } from "@/modules/licenses/status";

const PAGE_SIZE = 8;

const BAR_FILL: Record<LimitStatus, string> = {
  unlimited: "bg-muted-foreground/50",
  ok: "bg-success",
  near: "bg-warning",
  at_limit: "bg-warning",
  over: "bg-danger",
};

function save(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

export function AnalyticsPage() {
  const [params, setParams] = useSearchParams();
  const range = parseRange(params.get("range"));
  const { permissions } = useAuth();
  const canExport = can(permissions, "analytics.export");
  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState(false);

  const query = useQuery({
    queryKey: ["platform", "analytics", range],
    queryFn: () => getPlatformAnalytics(range),
    placeholderData: keepPreviousData,
    refetchInterval: 120_000,
  });

  function setRange(next: AnalyticsRange) {
    setParams(next === "all" ? {} : { range: next }, { replace: true });
  }

  async function exportCsv() {
    setExporting(true);
    setExportError(false);
    try {
      save(await downloadAnalyticsCsv(range), `usage-analytics-${range}.csv`);
    } catch {
      setExportError(true);
    } finally {
      setExporting(false);
    }
  }

  const data = query.data;
  const description =
    range === "all"
      ? "Platform-wide adoption, capacity, and revenue overview"
      : `New in the last ${RANGE_WORDS[range]}, compared with the previous ${RANGE_WORDS[range]}. Active licenses and the organizations table show the current state.`;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Usage & Analytics"
        description={description}
        actions={
          <>
            <RangeSwitch value={range} onChange={setRange} />
            {canExport ? (
              <Button
                variant="outline"
                onClick={() => void exportCsv()}
                disabled={exporting}
                className="print:hidden"
              >
                <Download className="size-4" aria-hidden="true" />
                {exporting ? "Exporting…" : "Export CSV"}
              </Button>
            ) : null}
            {canExport ? (
              <Button variant="outline" onClick={() => window.print()} className="print:hidden">
                <Printer className="size-4" aria-hidden="true" />
                Export PDF
              </Button>
            ) : null}
          </>
        }
      />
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
          <KpiGrid data={data} />
          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
            <RevenueCard data={data} />
            <NewOrganizationsCard data={data} />
            <GrowthCard data={data} />
            <CapacityCard data={data} />
          </div>
          <OrganizationsTable rows={data.organizations} range={range} />
        </>
      ) : null}
    </div>
  );
}

// ------------------------------------------------------------------ KPI cards

function ChangePill({ change, windowed }: { change: number | null; windowed: boolean }) {
  if (!windowed) {
    return null;
  }
  if (change === null) {
    return <Badge tone="neutral">No earlier period</Badge>;
  }
  const up = change >= 0;
  const Icon = up ? TrendingUp : TrendingDown;
  return (
    <Badge tone={up ? "success" : "danger"} className="gap-1">
      <Icon className="size-3" aria-hidden="true" />
      {formatChange(change)}
    </Badge>
  );
}

function Kpi({
  label,
  icon: Icon,
  value,
  change,
  windowed,
  note,
}: {
  label: string;
  icon: LucideIcon;
  value: string;
  change: number | null;
  windowed: boolean;
  note?: string;
}) {
  return (
    <Card className="p-4 break-inside-avoid">
      <div className="flex items-center justify-between gap-2">
        <p className="text-sm text-muted-foreground">{label}</p>
        <Icon className="size-4 text-muted-foreground" aria-hidden="true" />
      </div>
      <p className="mt-1 text-3xl font-semibold tabular-nums">{value}</p>
      <div className="mt-2 flex min-h-5 flex-wrap items-center gap-2">
        <ChangePill change={change} windowed={windowed} />
        {note ? <span className="text-xs text-muted-foreground">{note}</span> : null}
      </div>
    </Card>
  );
}

function KpiGrid({ data }: { data: PlatformAnalytics }) {
  const { kpis, windowed } = data;
  const [first, ...otherCurrencies] = kpis.revenue;
  return (
    <section aria-label="Key numbers" className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
      <Kpi
        label="Organizations"
        icon={Building2}
        value={formatCount(kpis.organizations.value)}
        change={kpis.organizations.change}
        windowed={windowed}
      />
      <Kpi
        label="Campuses"
        icon={Landmark}
        value={formatCount(kpis.campuses.value)}
        change={kpis.campuses.change}
        windowed={windowed}
      />
      <Kpi
        label="Active Licenses"
        icon={BadgeCheck}
        value={formatCount(kpis.active_licenses.value)}
        change={null}
        windowed={false}
        note="Current count"
      />
      <Kpi
        label="Total Students"
        icon={GraduationCap}
        value={formatCount(kpis.students.value)}
        change={kpis.students.change}
        windowed={windowed}
      />
      <Kpi
        label="Total Courses"
        icon={BookOpen}
        value={formatCount(kpis.courses.value)}
        change={kpis.courses.change}
        windowed={windowed}
      />
      <Kpi
        label="Total Staff / Faculty"
        icon={UserCog}
        value={formatCount(kpis.staff.value)}
        change={kpis.staff.change}
        windowed={windowed}
      />
      <Kpi
        label="Revenue Collected"
        icon={Wallet}
        value={first ? formatMoney(first.value_minor, first.currency, true) : "0"}
        change={first?.change ?? null}
        windowed={windowed && Boolean(first)}
        note={
          otherCurrencies.length > 0
            ? otherCurrencies.map((r) => formatMoney(r.value_minor, r.currency, true)).join(" · ")
            : undefined
        }
      />
      <Kpi
        label="Total Storage Used"
        icon={HardDrive}
        value={formatStorage(kpis.storage_gb.value)}
        change={kpis.storage_gb.change}
        windowed={windowed}
      />
    </section>
  );
}

// ------------------------------------------------------------------ chart cards

function Panel({
  title,
  children,
  action,
}: {
  title: string;
  children: React.ReactNode;
  action?: React.ReactNode;
}) {
  return (
    <Card className="flex flex-col p-4 break-inside-avoid">
      <div className="mb-3 flex items-center justify-between gap-2">
        <h2 className="text-sm font-semibold">{title}</h2>
        {action}
      </div>
      {children}
    </Card>
  );
}

function labelsOf(data: PlatformAnalytics): string[] {
  return data.buckets.map((b) => bucketLabel(b, data.bucket));
}

function RevenueCard({ data }: { data: PlatformAnalytics }) {
  const { currencies, series } = data.charts.revenue;
  const [picked, setPicked] = useState<string | null>(null);
  const currency = picked && currencies.includes(picked) ? picked : (currencies[0] ?? null);
  return (
    <Panel
      title="Revenue Growth"
      action={
        currencies.length > 1 ? (
          <NativeSelect
            aria-label="Currency"
            className="h-7 w-auto py-0 text-xs print:hidden"
            value={currency ?? ""}
            onChange={(e) => setPicked(e.target.value)}
          >
            {currencies.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </NativeSelect>
        ) : currency ? (
          <span className="text-xs text-muted-foreground">{currency}</span>
        ) : null
      }
    >
      {currency ? (
        <LineChart
          labels={labelsOf(data)}
          series={[
            {
              label: `Revenue (${currency})`,
              values: (series[currency] ?? []).map((v) => v / 100),
              stroke: "stroke-chart-1",
              fill: "fill-chart-1",
              swatch: "bg-chart-1",
            },
          ]}
          area
          summary={`Revenue collected per period in ${currency}`}
        />
      ) : (
        <p className="py-10 text-center text-sm text-muted-foreground">No payments recorded yet.</p>
      )}
    </Panel>
  );
}

function NewOrganizationsCard({ data }: { data: PlatformAnalytics }) {
  return (
    <Panel title="New Organizations">
      <BarChart
        labels={labelsOf(data)}
        values={data.charts.new_organizations}
        fill="fill-chart-2"
        summary="Organizations created per period"
      />
    </Panel>
  );
}

function GrowthCard({ data }: { data: PlatformAnalytics }) {
  return (
    <Panel title="Student & Staff Growth">
      <LineChart
        labels={labelsOf(data)}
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
        ]}
        summary="Active students and staff over time"
      />
    </Panel>
  );
}

function capacityText(item: AnalyticsCapacityItem): string {
  const what = item.limit_name ? `${item.limit_name.toLowerCase()} capacity` : "capacity";
  return `${item.name} — ${Math.round(item.percent)}% ${what}`;
}

function CapacityCard({ data }: { data: PlatformAnalytics }) {
  const { near, top } = data.capacity;
  const listed = (near.length > 0 ? near : top).slice(0, 3);
  return (
    <Panel
      title="Capacity & Upsell Insights"
      action={
        near.length > 0 ? (
          <Badge tone="warning">Near Capacity ({near.length})</Badge>
        ) : (
          <Badge tone="success">Healthy</Badge>
        )
      }
    >
      {listed.length === 0 ? (
        <p className="py-6 text-center text-sm text-muted-foreground">
          No organization has a plan limit to measure yet.
        </p>
      ) : (
        <>
          <p className="mb-2 text-xs text-muted-foreground">
            {near.length > 0
              ? "Organizations using 80% or more of a plan limit"
              : "Top consuming organizations"}
          </p>
          <ul className="space-y-3">
            {listed.map((item) => (
              <li key={item.id}>
                <p className="mb-1 text-sm">{capacityText(item)}</p>
                <div
                  className="h-2 overflow-hidden rounded-full bg-muted"
                  role="progressbar"
                  aria-valuemin={0}
                  aria-valuemax={100}
                  aria-valuenow={Math.min(Math.round(item.percent), 100)}
                  aria-label={capacityText(item)}
                >
                  <div
                    className={`h-full rounded-full ${BAR_FILL[item.status]}`}
                    style={{ width: `${Math.min(item.percent, 100)}%` }}
                  />
                </div>
              </li>
            ))}
          </ul>
        </>
      )}
      {near.length > 0 && near[0] ? (
        <Link
          to={`/licenses/${near[0].id}`}
          className={`${buttonVariants()} mt-4 w-full print:hidden`}
        >
          Upgrade Prompt
        </Link>
      ) : null}
    </Panel>
  );
}

// ------------------------------------------------------------------ organizations table

function OrganizationsTable({ rows, range }: { rows: AnalyticsOrgRow[]; range: AnalyticsRange }) {
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [showFilter, setShowFilter] = useState(false);
  const [page, setPage] = useState(1);

  const needle = search.trim().toLowerCase();
  const shown = rows.filter(
    (r) =>
      (!needle || r.name.toLowerCase().includes(needle) || r.code.toLowerCase().includes(needle)) &&
      (!status || r.plan_status === status),
  );
  const pages = Math.max(1, Math.ceil(shown.length / PAGE_SIZE));
  const current = Math.min(page, pages);
  const pageRows = shown.slice((current - 1) * PAGE_SIZE, current * PAGE_SIZE);

  return (
    <Card className="p-4">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-sm font-semibold">Organizations</h2>
        <div className="flex flex-wrap items-center gap-2 print:hidden">
          <div className="relative">
            <Search
              className="absolute top-2.5 left-2.5 size-4 text-muted-foreground"
              aria-hidden="true"
            />
            <Input
              aria-label="Search organizations"
              placeholder="Search organizations..."
              className="w-60 pl-8"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
            />
          </div>
          <Button
            variant="outline"
            aria-expanded={showFilter}
            onClick={() => setShowFilter((v) => !v)}
          >
            <SlidersHorizontal className="size-4" aria-hidden="true" />
            Filter
          </Button>
          {showFilter ? (
            <NativeSelect
              aria-label="Plan status"
              className="w-auto"
              value={status}
              onChange={(e) => {
                setStatus(e.target.value);
                setPage(1);
              }}
            >
              <option value="">All statuses</option>
              {Object.entries(STATUS_LABEL).map(([key, label]) => (
                <option key={key} value={key}>
                  {label}
                </option>
              ))}
            </NativeSelect>
          ) : null}
        </div>
      </div>
      {shown.length === 0 ? (
        <EmptyState
          title={rows.length === 0 ? "No organizations yet" : "No organization matches"}
          description={
            rows.length === 0
              ? "Organizations appear here once they are created."
              : "Try a different search or status."
          }
        />
      ) : (
        <>
          <div className="overflow-x-auto">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Organization</TableHead>
                  <TableHead>Plan</TableHead>
                  <TableHead>Plan Status</TableHead>
                  <TableHead>Limit Usage</TableHead>
                  <TableHead>Students / Staff / Courses</TableHead>
                  <TableHead>Storage</TableHead>
                  <TableHead className="print:hidden">
                    <span className="sr-only">Actions</span>
                  </TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {pageRows.map((row) => (
                  <TableRow key={row.id}>
                    <TableCell className="font-medium">{row.name}</TableCell>
                    <TableCell>
                      <Badge tone="neutral" className="bg-transparent">
                        {row.plan_name}
                      </Badge>
                    </TableCell>
                    <TableCell>
                      <Badge tone={STATUS_TONE[row.plan_status]}>
                        {STATUS_LABEL[row.plan_status]}
                      </Badge>
                    </TableCell>
                    <TableCell>
                      <UsageBar percent={row.usage_percent} status={row.usage_status} />
                    </TableCell>
                    <TableCell className="tabular-nums">
                      {formatCount(row.students)} / {formatCount(row.staff)} /{" "}
                      {formatCount(row.courses)}
                    </TableCell>
                    <TableCell className="tabular-nums">{formatStorage(row.storage_gb)}</TableCell>
                    <TableCell className="print:hidden">
                      <Link
                        to={
                          range === "all"
                            ? `/analytics/${row.id}`
                            : `/analytics/${row.id}?range=${range}`
                        }
                        className={buttonVariants({ variant: "outline", size: "sm" })}
                      >
                        View Analytics
                      </Link>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
          <div className="mt-3 flex items-center justify-between text-sm text-muted-foreground print:hidden">
            <span>
              {shown.length} organization{shown.length === 1 ? "" : "s"}
            </span>
            <div className="flex items-center gap-2">
              <Button
                variant="outline"
                size="sm"
                disabled={current <= 1}
                onClick={() => setPage(current - 1)}
              >
                Previous
              </Button>
              <span>
                Page {current} of {pages}
              </span>
              <Button
                variant="outline"
                size="sm"
                disabled={current >= pages}
                onClick={() => setPage(current + 1)}
              >
                Next
              </Button>
            </div>
          </div>
        </>
      )}
    </Card>
  );
}

function UsageBar({ percent, status }: { percent: number | null; status: LimitStatus }) {
  if (percent === null) {
    return <span className="text-sm text-muted-foreground">No limit</span>;
  }
  return (
    <div className="flex items-center gap-2">
      <div
        className="h-2 w-24 overflow-hidden rounded-full bg-muted"
        role="progressbar"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={Math.min(Math.round(percent), 100)}
        aria-label="Limit usage"
      >
        <div
          className={`h-full rounded-full ${BAR_FILL[status]}`}
          style={{ width: `${Math.min(percent, 100)}%` }}
        />
      </div>
      <span className="text-sm tabular-nums">{Math.round(percent)}%</span>
    </div>
  );
}
