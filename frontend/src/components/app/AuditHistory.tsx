import { keepPreviousData, useQuery } from "@tanstack/react-query";
import * as React from "react";
import { DataTable, type DataColumn } from "@/components/app/DataTable";
import { Badge } from "@/components/ui/badge";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { api, type Query } from "@/lib/api";
import { camelToLabel, formatDateTime } from "@/lib/utils";

export interface AuditEvent {
  id: string;
  occurredAt: string;
  action: string;
  entityType?: string | null;
  entityId?: string | null;
  actorName?: string | null;
  metadata: Record<string, any>;
  outcome?: "success" | "denied" | "failed";
  reason?: string | null;
  beforeState?: Record<string, unknown> | null;
  afterState?: Record<string, unknown> | null;
  correlationId?: string | null;
}

/** "institution.campus.updated" -> "Campus updated". */
export function actionLabel(action: string) {
  if (action === "auth.permission_denied") return "Permission denied";
  const parts = action.split(".");
  const verb = parts[parts.length - 1].replace(/_/g, " ");
  const subject = parts.length > 2 ? parts[parts.length - 2].replace(/_/g, " ") : (parts[0] ?? "");
  return camelToLabel(`${subject} ${verb}`).replace(/\s+/g, " ").trim().replace(/^./, (c) => c.toUpperCase());
}

function show(value: unknown): string {
  if (value === null || value === undefined || value === "") return "—";
  if (Array.isArray(value)) {
    if (value.length === 0) return "none";
    return value
      .map((v) => (v && typeof v === "object" && "label" in v ? `${(v as any).count} ${(v as any).label}` : show(v)))
      .join(", ");
  }
  return typeof value === "object" ? JSON.stringify(value) : String(value);
}

export const isDenied = (action: string) => action.endsWith("_denied");
/** Refused attempts: rule refusals, permission denials, and rows written before `outcome` existed. */
const wasRefused = (e: AuditEvent) => e.outcome === "denied" || isDenied(e.action);

/** Before/after values of an update, or the created values. */
function Details({ event }: { event: AuditEvent }) {
  const { metadata } = event;
  if (wasRefused(event)) {
    const blocking = (metadata.blockers ?? []) as { label: string; count: number }[];
    return (
      <div className="space-y-0.5 text-xs">
        <p>{event.reason ?? metadata.reason ?? "Refused"}</p>
        {metadata.permission && <p className="text-muted-foreground">Needed permission: {metadata.permission}</p>}
        {metadata.request && <p className="text-muted-foreground">Request: {metadata.request}</p>}
        {blocking.length > 0 && <p className="text-muted-foreground">Blocked by: {show(blocking)}</p>}
        {metadata.code && <p className="text-muted-foreground">Code: {metadata.code}</p>}
      </div>
    );
  }
  if (event.afterState && Object.keys(event.afterState).length > 0) {
    return (
      <ul className="space-y-0.5 text-xs">
        {Object.entries(event.afterState).map(([key, value]) => (
          <li key={key}>
            <span className="font-medium">{key}</span>:{" "}
            <span className="text-muted-foreground">{show(event.beforeState?.[key])}</span> → <span>{show(value)}</span>
          </li>
        ))}
      </ul>
    );
  }
  const changes = metadata.changes as Record<string, [unknown, unknown]> | undefined;
  if (changes && Object.keys(changes).length > 0) {
    return (
      <ul className="space-y-0.5 text-xs">
        {Object.entries(changes).map(([field, pair]) => (
          <li key={field}>
            <span className="font-medium">{camelToLabel(field.replace(/_([a-z])/g, (_, c: string) => c.toUpperCase()))}</span>:{" "}
            <span className="text-muted-foreground">{show(pair[0])}</span> → <span>{show(pair[1])}</span>
          </li>
        ))}
      </ul>
    );
  }
  const { changes: _ignored, legalIdentityChanged: _legal, ...rest } = metadata;
  const entries = Object.entries(rest).filter(([k]) => k !== "values");
  const values = (metadata.values ?? {}) as Record<string, unknown>;
  const all = [...Object.entries(values), ...entries];
  if (all.length === 0) return <span className="text-muted-foreground">—</span>;
  return (
    <ul className="space-y-0.5 text-xs text-muted-foreground">
      {all.slice(0, 6).map(([k, v]) => (
        <li key={k}>
          {camelToLabel(k.replace(/_([a-z])/g, (_, c: string) => c.toUpperCase()))}: {show(v)}
        </li>
      ))}
    </ul>
  );
}

const columns: DataColumn<AuditEvent>[] = [
  { id: "when", header: "When", sortKey: "occurredAt", className: "whitespace-nowrap", cell: (e) => formatDateTime(e.occurredAt) },
  { id: "who", header: "By", cell: (e) => e.actorName ?? <span className="text-muted-foreground">System</span> },
  { id: "what", header: "Action", sortKey: "action", cell: (e) => (
      <span className="flex items-center gap-2">
        <span className="font-medium">{actionLabel(e.action)}</span>
        {wasRefused(e) && <Badge variant="danger">Refused</Badge>}
      </span>
    ),
  },
  { id: "details", header: "Details", cell: (e) => <Details event={e} /> },
];

/** Paginated audit list, optionally narrowed to one record. Requires `audit.read` on the API. */
export function AuditList({ filters = {}, pageSize = 10 }: { filters?: Query; pageSize?: number }) {
  const [page, setPage] = React.useState(1);
  const [sort, setSort] = React.useState<{ key: string; desc: boolean } | null>(null);
  const key = JSON.stringify(filters);
  React.useEffect(() => setPage(1), [key]);
  const params: Query = { ...filters, page, pageSize, sort: sort ? `${sort.desc ? "-" : ""}${sort.key}` : "-occurredAt" };
  const list = useQuery({
    queryKey: ["/institution/audit", params],
    queryFn: () => api.get<AuditEvent[]>("/institution/audit", params),
    placeholderData: keepPreviousData,
  });
  return (
    <DataTable
      columns={columns}
      rows={list.data?.data ?? []}
      rowKey={(e) => e.id}
      loading={list.isFetching}
      error={list.error}
      onRetry={() => list.refetch()}
      total={list.data?.meta.total ?? 0}
      page={page}
      pageSize={pageSize}
      onPageChange={setPage}
      sort={sort}
      onSortChange={setSort}
      emptyTitle="No history yet"
      emptyDescription="Changes to this record will appear here."
    />
  );
}

export function AuditHistoryDialog({
  open, onOpenChange, title, entityType, entityId,
}: { open: boolean; onOpenChange: (o: boolean) => void; title: string; entityType: string; entityId: string }) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent wide>
        <DialogHeader>
          <DialogTitle>History: {title}</DialogTitle>
          <DialogDescription>Who changed what, newest first.</DialogDescription>
        </DialogHeader>
        {open && <AuditList filters={{ entityType, entityId }} pageSize={8} />}
      </DialogContent>
    </Dialog>
  );
}
