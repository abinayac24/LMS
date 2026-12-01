import { useQuery } from "@tanstack/react-query";
import {
  Building2,
  HardDrive,
  Users,
  Activity,
  Mail,
  RefreshCw,
  Server,
  Database,
  Cpu,
  Layers,
} from "lucide-react";

import { getDashboardHealth, getDashboardSummary } from "@/api/platform";
import { useCurrentUser } from "@/auth/AuthProvider";
import { KpiCard } from "@/components/shared/KpiCard";
import { PageHeader } from "@/components/shared/PageHeader";
import { ErrorState, LoadingState } from "@/components/shared/States";
import { StatusBadge } from "@/components/shared/StatusBadge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/primitives";

export function DashboardPage() {
  const me = useCurrentUser();

  const summaryQuery = useQuery({
    queryKey: ["platform", "dashboard", "summary"],
    queryFn: getDashboardSummary,
  });

  const healthQuery = useQuery({
    queryKey: ["platform", "dashboard", "health"],
    queryFn: getDashboardHealth,
    refetchInterval: 30_000,
  });

  const isPending = summaryQuery.isPending || healthQuery.isPending;
  const isError = summaryQuery.isError || healthQuery.isError;
  const error = summaryQuery.error || healthQuery.error;

  const handleRefresh = () => {
    summaryQuery.refetch();
    healthQuery.refetch();
  };

  const summary = summaryQuery.data;
  const health = healthQuery.data;

  const hasNoOrgs = summary && summary.organizations.total === 0;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <PageHeader title="Dashboard" description={`Welcome, ${me.full_name}.`} />
        <Button
          variant="outline"
          size="sm"
          onClick={handleRefresh}
          disabled={isPending}
          className="self-start sm:self-auto"
        >
          <RefreshCw
            className={`mr-2 size-4 ${isPending ? "animate-spin" : ""}`}
            aria-hidden="true"
          />
          Refresh
        </Button>
      </div>

      {isError ? (
        <ErrorState error={error} onRetry={handleRefresh} />
      ) : isPending ? (
        <LoadingState label="Loading dashboard metrics…" rows={4} />
      ) : (
        <>
          {hasNoOrgs ? (
            <Card className="p-4 text-sm text-muted-foreground">
              No organizations yet. Organizations created will appear in the metrics summary below.
            </Card>
          ) : null}

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <KpiCard
              label="Organizations"
              value={summary?.organizations.total ?? 0}
              icon={Building2}
              detail={
                summary
                  ? `${summary.organizations.active} active · ${summary.organizations.suspended} suspended`
                  : undefined
              }
            />
            <KpiCard
              label="Workspaces"
              value={summary?.workspaces.total ?? 0}
              icon={HardDrive}
              detail={summary ? `${summary.workspaces.active} active` : undefined}
            />
            <KpiCard
              label="Platform Users"
              value={summary?.platform_users.total ?? 0}
              icon={Users}
              detail={
                summary
                  ? `${summary.platform_users.active} active · ${summary.platform_users.suspended} suspended`
                  : undefined
              }
            />
            <KpiCard
              label="Active Platform Sessions"
              value={summary?.active_platform_sessions ?? 0}
              icon={Activity}
              detail="Logged-in platform administrators"
            />
            <KpiCard
              label="Pending Invitations"
              value={
                summary
                  ? summary.pending_invitations.platform + summary.pending_invitations.tenant
                  : 0
              }
              icon={Mail}
              detail={
                summary
                  ? `${summary.pending_invitations.platform} platform · ${summary.pending_invitations.tenant} tenant`
                  : undefined
              }
            />
          </div>

          <Card className="p-6">
            <h3 className="mb-4 text-base font-semibold">Service Health</h3>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div className="flex items-center justify-between rounded-lg border p-3">
                <div className="flex items-center gap-2">
                  <Server className="size-4 text-muted-foreground" aria-hidden="true" />
                  <span className="text-sm font-medium">API Service</span>
                </div>
                <StatusBadge status={health?.api ?? "down"} />
              </div>

              <div className="flex items-center justify-between rounded-lg border p-3">
                <div className="flex items-center gap-2">
                  <Database className="size-4 text-muted-foreground" aria-hidden="true" />
                  <span className="text-sm font-medium">Database</span>
                </div>
                <StatusBadge status={health?.database ?? "down"} />
              </div>

              <div className="flex items-center justify-between rounded-lg border p-3">
                <div className="flex items-center gap-2">
                  <Layers className="size-4 text-muted-foreground" aria-hidden="true" />
                  <span className="text-sm font-medium">Redis</span>
                </div>
                <StatusBadge status={health?.redis ?? "down"} />
              </div>

              <div className="flex items-center justify-between rounded-lg border p-3">
                <div className="flex items-center gap-2">
                  <Cpu className="size-4 text-muted-foreground" aria-hidden="true" />
                  <span className="text-sm font-medium">Background Worker</span>
                </div>
                <StatusBadge status={health?.worker ?? "down"} />
              </div>
            </div>
            {health?.checked_at ? (
              <p className="mt-4 text-xs text-muted-foreground">
                Last checked: {new Date(health.checked_at).toLocaleTimeString()}
              </p>
            ) : null}
          </Card>
        </>
      )}
    </div>
  );
}
