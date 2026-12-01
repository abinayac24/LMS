import { useQuery } from "@tanstack/react-query";
import * as React from "react";
import { useParams } from "react-router-dom";
import { AuditList } from "@/components/app/AuditHistory";
import { Breadcrumbs, PageHeader, PermissionGate, StatusBadge } from "@/components/app/Common";
import { ErrorState } from "@/components/app/States";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { api } from "@/lib/api";
import { P } from "@/lib/permissions";
import { formatDateTime } from "@/lib/utils";
import type { Row } from "@/features/resource/ResourcePage";

export interface DetailConfig {
  /** Collection path, e.g. "/campuses". */
  endpoint: string;
  singular: string;
  listLabel: string;
  listPath: string;
  /** Label/value pairs in the summary card. */
  summary: (row: Row) => { label: string; value: React.ReactNode }[];
  /** Header badges next to the title. */
  badges?: (row: Row) => React.ReactNode;
  /** Audit entity type for the History card (needs audit.read). */
  historyEntity?: string;
  /** The API exposes `{endpoint}/{id}/dependents`. */
  dependents?: boolean;
}

interface Dependents {
  total: number;
  items: { label: string; count: number; note?: string | null }[];
}

const blank = <span className="text-muted-foreground">—</span>;

/** Read-only detail page: summary, related records, metadata and audit history. */
export function DetailPage({ config }: { config: DetailConfig }) {
  const { id = "" } = useParams();
  const query = useQuery({ queryKey: [config.endpoint, "detail", id], queryFn: async () => (await api.get<Row>(`${config.endpoint}/${id}`)).data });
  const deps = useQuery({
    queryKey: ["dependents", config.endpoint, id],
    enabled: !!config.dependents && !!query.data,
    queryFn: async () => (await api.get<Dependents>(`${config.endpoint}/${id}/dependents`)).data,
  });
  const row = query.data;
  const title = row ? String(row.name ?? row.title ?? config.singular) : config.singular;

  return (
    <div className="space-y-5">
      <Breadcrumbs items={[{ label: "Institution" }, { label: config.listLabel, to: config.listPath }, { label: title }]} />
      {query.isLoading ? (
        <Skeleton className="h-64 w-full" />
      ) : query.error || !row ? (
        <ErrorState error={query.error ?? new Error("Not found")} onRetry={() => query.refetch()} />
      ) : (
        <>
          <PageHeader
            title={title}
            description={row.code ? `Code ${row.code}` : undefined}
            actions={
              <>
                {config.badges?.(row)}
                <StatusBadge status={row.status} />
              </>
            }
          />
          <div className="grid gap-5 lg:grid-cols-3">
            <Card className="lg:col-span-2">
              <CardHeader>
                <CardTitle>Details</CardTitle>
              </CardHeader>
              <CardContent>
                <dl className="grid gap-x-6 gap-y-3 sm:grid-cols-2">
                  {config.summary(row).map((item) => (
                    <div key={item.label}>
                      <dt className="text-xs font-medium uppercase tracking-wide text-muted-foreground">{item.label}</dt>
                      <dd className="mt-0.5 text-sm">{item.value === null || item.value === undefined || item.value === "" ? blank : item.value}</dd>
                    </div>
                  ))}
                </dl>
              </CardContent>
            </Card>
            <div className="space-y-5">
              {config.dependents && (
                <Card>
                  <CardHeader>
                    <CardTitle>Related records</CardTitle>
                    <CardDescription>Active records under this {config.singular}.</CardDescription>
                  </CardHeader>
                  <CardContent>
                    {deps.isLoading ? (
                      <Skeleton className="h-16 w-full" />
                    ) : (
                      <ul className="space-y-1 text-sm">
                        {/* Rows with a note are rules (e.g. "primary campus"), not counts of records. */}
                        {(deps.data?.items ?? []).filter((i) => !i.note).map((i) => (
                          <li key={i.label} className="flex justify-between gap-3">
                            <span className="capitalize">{i.label}</span>
                            <span className="font-medium tabular-nums">{i.count}</span>
                          </li>
                        ))}
                      </ul>
                    )}
                  </CardContent>
                </Card>
              )}
              <Card>
                <CardHeader>
                  <CardTitle>Record</CardTitle>
                </CardHeader>
                <CardContent className="space-y-1 text-sm">
                  <div>Created: {formatDateTime(row.createdAt)}</div>
                  <div>Last updated: {formatDateTime(row.updatedAt)}</div>
                  {row.version !== undefined && <div>Version: {row.version}</div>}
                </CardContent>
              </Card>
            </div>
          </div>
          {config.historyEntity && (
            <PermissionGate permission={P.AUDIT_READ}>
              <Card>
                <CardHeader>
                  <CardTitle>History</CardTitle>
                  <CardDescription>Who changed this {config.singular}, newest first.</CardDescription>
                </CardHeader>
                <CardContent>
                  <AuditList filters={{ entityType: config.historyEntity, entityId: id }} pageSize={8} />
                </CardContent>
              </Card>
            </PermissionGate>
          )}
        </>
      )}
    </div>
  );
}
