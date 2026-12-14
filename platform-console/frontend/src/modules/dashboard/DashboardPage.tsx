import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  BadgeCheck,
  Building2,
  ClipboardList,
  Database,
  IndianRupee,
  Mail,
  RefreshCw,
  School,
  Server,
  type LucideIcon,
} from "lucide-react";
import { Link } from "react-router";

import {
  getDashboardHealth,
  getDashboardOrganizations,
  getDashboardSummary,
  type DashboardOrgItem,
} from "@/api/platform";
import { useAuth } from "@/auth/AuthProvider";
import { can } from "@/auth/permissions";
import { PageHeader } from "@/components/shared/PageHeader";
import { ErrorState, LoadingState } from "@/components/shared/States";
import { StatusBadge } from "@/components/shared/StatusBadge";
import {
  Badge,
  Card,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/primitives";
import { Button } from "@/components/ui/button";

function formatMoney(minor: number, currency: string) {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: currency || "INR",
    maximumFractionDigits: 0,
  }).format(minor / 100);
}

function StatCard({
  label,
  value,
  hint,
  icon: Icon,
}: {
  label: string;
  value: string | number;
  hint: string;
  icon: LucideIcon;
}) {
  return (
    <Card className="h-full p-5">
      <div className="flex items-center gap-2 text-sm font-medium text-muted-foreground">
        <Icon className="size-4" aria-hidden="true" />
        {label}
      </div>
      <p className="mt-2 text-3xl font-bold tabular-nums">{value}</p>
      <p className="mt-1 text-xs text-muted-foreground">{hint}</p>
    </Card>
  );
}

const ORG_STATUS: Record<
  string,
  { label: string; tone: "success" | "warning" | "danger" | "neutral" }
> = {
  active: { label: "Active", tone: "success" },
  in_grace: { label: "In grace", tone: "warning" },
  restricted: { label: "Restricted", tone: "danger" },
  suspended: { label: "Suspended", tone: "danger" },
};

function OrgStatus({ status }: { status: string }) {
  const s = ORG_STATUS[status] ?? { label: status, tone: "neutral" as const };
  return <Badge tone={s.tone}>{s.label}</Badge>;
}

function UsageBar({ percent }: { percent: number | null | undefined }) {
  if (percent == null) {
    return <span className="text-xs text-muted-foreground">Not available</span>;
  }
  const shown = Math.min(Math.max(percent, 0), 100);
  const bar = percent >= 100 ? "bg-danger" : percent >= 80 ? "bg-warning" : "bg-primary";
  return (
    <div className="flex items-center gap-2" data-testid="usage-bar">
      <div
        className="h-2 w-28 overflow-hidden rounded-full bg-muted"
        role="progressbar"
        aria-label="Overall usage"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={Math.round(percent)}
      >
        <div className={`h-full rounded-full ${bar}`} style={{ width: `${shown}%` }} />
      </div>
      <span className="w-10 text-xs font-medium tabular-nums text-muted-foreground">
        {Math.round(percent)}%
      </span>
    </div>
  );
}

const HEALTH_ITEMS = [
  { key: "api", label: "API Service", icon: Server },
  { key: "database", label: "Database", icon: Database },
  { key: "redis", label: "Redis", icon: Activity },
  { key: "worker", label: "Background Worker", icon: RefreshCw },
] as const;

const REFRESH_OPTIONS = [
  { label: "Off", short: "", ms: 0 },
  { label: "Every 1 min", short: "1m", ms: 60_000 },
  { label: "Every 5 min", short: "5m", ms: 300_000 },
  { label: "Every 10 min", short: "10m", ms: 600_000 },
  { label: "Every 30 min", short: "30m", ms: 1_800_000 },
  { label: "Every 1 hr", short: "1h", ms: 3_600_000 },
] as const;

export function DashboardPage() {
  const { state, permissions } = useAuth();
  const [refreshMs, setRefreshMs] = useState<number>(0);
  const [menuOpen, setMenuOpen] = useState(false);
  const canViewAnalytics = can(permissions, "analytics.view");
  const fullName = state.kind === "signedIn" ? state.me.full_name : null;

  const summaryQuery = useQuery({
    queryKey: ["platform", "dashboard", "summary"],
    queryFn: getDashboardSummary,
    refetchInterval: refreshMs || false,
  });

  const healthQuery = useQuery({
    queryKey: ["platform", "dashboard", "health"],
    queryFn: getDashboardHealth,
    refetchInterval: refreshMs || false,
  });

  const orgsQuery = useQuery({
    queryKey: ["platform", "dashboard", "organizations"],
    queryFn: getDashboardOrganizations,
    refetchInterval: refreshMs || false,
  });

  const isPending = summaryQuery.isPending || healthQuery.isPending;
  const isError = summaryQuery.isError || healthQuery.isError;
  const error = summaryQuery.error || healthQuery.error;

  const refresh = () => {
    void summaryQuery.refetch();
    void healthQuery.refetch();
    void orgsQuery.refetch();
  };

  const isFetching =
    summaryQuery.isFetching || healthQuery.isFetching || orgsQuery.isFetching;

  const summary = summaryQuery.data;
  const health = healthQuery.data;
  const orgs: DashboardOrgItem[] = orgsQuery.data ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <PageHeader title="Dashboard" description={`Welcome, ${fullName ?? "Super User"}.`} />
        <div className="flex flex-wrap items-center gap-2">
          <Link to="/analytics">
            <Button variant="outline" size="sm" className="gap-2">
              <Activity className="size-4" />
              View Full Analytics
            </Button>
          </Link>
          <div className="relative inline-flex h-8 items-center rounded-md border border-input bg-card text-sm font-medium shadow-xs">
            <button
              type="button"
              onClick={refresh}
              disabled={isFetching}
              className="inline-flex h-full items-center gap-2 rounded-l-md px-3 text-sm font-medium hover:bg-accent hover:text-accent-foreground disabled:opacity-50"
            >
              <RefreshCw className={`size-4 ${isFetching ? "animate-spin" : ""}`} />
              Refresh
              {refreshMs > 0 ? (
                <span className="text-xs text-muted-foreground">
                  ({REFRESH_OPTIONS.find((o) => o.ms === refreshMs)?.short})
                </span>
              ) : null}
            </button>
            <button
              type="button"
              aria-label="Auto refresh options"
              onClick={() => setMenuOpen((o) => !o)}
              className="inline-flex h-full items-center rounded-r-md border-l border-input px-2 text-xs text-muted-foreground hover:bg-accent hover:text-accent-foreground"
            >
              ▾
            </button>
            {menuOpen ? (
              <div className="absolute right-0 top-9 z-20 w-40 rounded-md border border-input bg-card p-1 shadow-md">
                {REFRESH_OPTIONS.map((opt) => (
                  <button
                    key={opt.ms}
                    type="button"
                    onClick={() => {
                      setRefreshMs(opt.ms);
                      setMenuOpen(false);
                    }}
                    className={`flex w-full items-center justify-between rounded-sm px-2.5 py-1.5 text-left text-sm hover:bg-accent hover:text-accent-foreground ${
                      refreshMs === opt.ms ? "bg-accent font-medium" : ""
                    }`}
                  >
                    <span>{opt.label}</span>
                  </button>
                ))}
              </div>
            ) : null}
          </div>
        </div>
      </div>

      {isPending ? (
        <LoadingState label="Loading dashboard…" rows={4} />
      ) : isError ? (
        <ErrorState error={error} onRetry={refresh} />
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <StatCard
              label="Organizations"
              value={summary?.organizations.total ?? 0}
              hint={`${summary?.organizations.active ?? 0} active · ${summary?.organizations.suspended ?? 0} suspended`}
              icon={Building2}
            />
            <StatCard
              label="Campuses"
              value={summary?.campuses.total ?? 0}
              hint={`${summary?.campuses.active ?? 0} active`}
              icon={School}
            />
            <StatCard
              label="Pending Invitations"
              value={summary?.pending_invitations.tenant ?? 0}
              hint="Organization invitations pending"
              icon={Mail}
            />
            <StatCard
              label="Active Licenses"
              value={summary?.licenses?.active ?? 0}
              hint={`${summary?.licenses?.in_grace ?? 0} in grace · ${summary?.licenses?.expiring_soon ?? 0} expiring soon`}
              icon={BadgeCheck}
            />
            <StatCard
              label="Monthly Revenue"
              value={formatMoney(
                summary?.revenue?.month_minor ?? 0,
                summary?.revenue?.currency ?? "INR",
              )}
              hint={`${summary?.revenue?.overdue_invoices ?? 0} overdue invoices`}
              icon={IndianRupee}
            />
            <Link
              to="/plan-requests"
              className="block rounded-xl transition-transform hover:-translate-y-0.5 focus-visible:outline-2"
            >
              <StatCard
                label="Pending Plan Requests"
                value={summary?.plan_requests?.pending ?? 0}
                hint="Waiting for approval"
                icon={ClipboardList}
              />
            </Link>
          </div>

          <Card className="p-5">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-base font-semibold">Service Health</h3>
              {health?.checked_at ? (
                <p className="text-xs text-muted-foreground">
                  Last checked: {new Date(health.checked_at).toLocaleTimeString()}
                </p>
              ) : null}
            </div>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {HEALTH_ITEMS.map(({ key, label, icon: Icon }) => {
                const value = health?.[key] ?? "down";
                const dot =
                  value === "ok" ? "bg-success" : value === "degraded" ? "bg-warning" : "bg-danger";
                return (
                  <div
                    key={key}
                    className="flex items-center justify-between rounded-lg border border-border/80 px-3.5 py-2.5"
                  >
                    <div className="flex items-center gap-2 text-sm font-medium">
                      <span className={`size-2 rounded-full ${dot}`} aria-hidden="true" />
                      <Icon className="size-4 text-muted-foreground" aria-hidden="true" />
                      {label}
                    </div>
                    <StatusBadge status={value} />
                  </div>
                );
              })}
            </div>
          </Card>

          <Card className="overflow-hidden">
            <div className="border-b border-border/80 px-5 py-4">
              <h3 className="text-base font-semibold">Organizations Overview</h3>
              <p className="text-sm text-muted-foreground">
                Plan, status and usage of every organization.
              </p>
            </div>
            {orgsQuery.isError ? (
              <div className="p-5">
                <ErrorState error={orgsQuery.error} onRetry={() => void orgsQuery.refetch()} />
              </div>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Organization</TableHead>
                    <TableHead>Plan</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Overall Usage</TableHead>
                    <TableHead>Primary Contact</TableHead>
                    <TableHead>Expiry</TableHead>
                    <TableHead className="text-right">Action</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {orgsQuery.isPending ? (
                    <TableRow>
                      <TableCell
                        colSpan={7}
                        className="py-6 text-center text-sm text-muted-foreground"
                      >
                        Loading organizations…
                      </TableCell>
                    </TableRow>
                  ) : orgs.length === 0 ? (
                    <TableRow>
                      <TableCell
                        colSpan={7}
                        className="py-6 text-center text-sm text-muted-foreground"
                      >
                        No organizations found.
                      </TableCell>
                    </TableRow>
                  ) : (
                    orgs.map((org) => (
                      <TableRow key={org.id}>
                        <TableCell>
                          <div className="font-medium">{org.name}</div>
                          <div className="text-xs text-muted-foreground">{org.code}</div>
                        </TableCell>
                        <TableCell>{org.plan_name}</TableCell>
                        <TableCell>
                          <OrgStatus status={org.status} />
                        </TableCell>
                        <TableCell>
                          <UsageBar percent={org.usage_percent} />
                        </TableCell>
                        <TableCell>
                          <div className="text-sm">{org.primary_contact_name ?? "—"}</div>
                          <div className="text-xs text-muted-foreground">
                            {org.primary_contact_email ?? "—"}
                          </div>
                        </TableCell>
                        <TableCell className="text-sm text-muted-foreground">
                          {org.expires_at ? new Date(org.expires_at).toLocaleDateString() : "—"}
                        </TableCell>
                        <TableCell className="text-right">
                          {canViewAnalytics ? (
                            <Link
                              to={`/analytics/${org.id}`}
                              className="text-xs font-medium text-primary hover:underline"
                            >
                              View Analytics
                            </Link>
                          ) : (
                            <span className="text-xs text-muted-foreground">—</span>
                          )}
                        </TableCell>
                      </TableRow>
                    ))
                  )}
                </TableBody>
              </Table>
            )}
          </Card>
        </>
      )}
    </div>
  );
}
