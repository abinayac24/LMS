import { ArrowLeft } from "lucide-react";
import { Link } from "react-router";

import { listAuthorizationHistory, type AuthorizationEvent } from "@/api/platform";
import { DataTable, type Column, type FilterDefinition } from "@/components/shared/DataTable";
import { PageHeader } from "@/components/shared/PageHeader";
import { formatDateTime } from "@/lib/format";
import { HISTORY_KEY } from "@/modules/roles/queries";

// The actions the server offers in this history (its allow-list), in words.
const HISTORY_ACTIONS = [
  { value: "role.created", label: "Role created" },
  { value: "role.updated", label: "Role updated" },
  { value: "role.deleted", label: "Role deleted" },
  { value: "role.permission_added", label: "Permission added to a role" },
  { value: "role.permission_removed", label: "Permission removed from a role" },
  { value: "role_assignment.created", label: "Role assigned" },
  { value: "role_assignment.active", label: "Role restored" },
  { value: "role_assignment.suspended", label: "Role suspended" },
  { value: "role_assignment.revoked", label: "Role revoked" },
  { value: "user.suspended", label: "Account suspended" },
  { value: "user.reactivated", label: "Account reactivated" },
  { value: "session.revoked", label: "Session ended" },
  { value: "session.revoked_all", label: "All sessions ended" },
  { value: "invitation.created", label: "Invitation created" },
  { value: "invitation.resent", label: "Invitation resent" },
  { value: "invitation.revoked", label: "Invitation revoked" },
] as const;

const LABELS: Record<string, string> = Object.fromEntries(
  HISTORY_ACTIONS.map((action) => [action.value, action.label]),
);

// A short, non-personal description of what changed, from the audit values.
function detailOf(event: AuthorizationEvent): string {
  const after = event.after_values ?? {};
  const before = event.before_values ?? {};
  if (typeof after["permission"] === "string") {
    return after["permission"];
  }
  if (typeof before["status"] === "string" && typeof after["status"] === "string") {
    return `${before["status"].toLowerCase()} → ${after["status"].toLowerCase()}`;
  }
  if (typeof after["count"] === "number") {
    return `${after["count"]} ${event.action === "session.revoked_all" ? "sessions" : "permissions"}`;
  }
  if (event.reason) {
    return event.reason.replace(/_/g, " ");
  }
  return "—";
}

const columns: Array<Column<AuthorizationEvent>> = [
  {
    id: "when",
    header: "When",
    sortField: "occurred_at",
    cell: (event) => formatDateTime(event.occurred_at),
  },
  {
    id: "action",
    header: "Action",
    cell: (event) => LABELS[event.action] ?? event.action,
  },
  { id: "detail", header: "Detail", cell: detailOf },
  {
    id: "actor",
    header: "By",
    cell: (event) => event.actor_name ?? <span className="text-muted-foreground">Unknown</span>,
  },
  {
    id: "request",
    header: "Request",
    cell: (event) => (
      <span className="font-mono text-xs text-muted-foreground">{event.request_id ?? "—"}</span>
    ),
  },
];

const filters: FilterDefinition[] = [
  { param: "action", label: "Action", options: HISTORY_ACTIONS },
];

export function AuthorizationHistoryPage() {
  return (
    <div className="space-y-6">
      <Link
        to="/roles"
        className="inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="size-4" aria-hidden="true" />
        All roles
      </Link>
      <PageHeader
        title="Authorization history"
        description="Who changed roles, access and sessions, newest first. Entries cannot be edited."
      />
      <DataTable<AuthorizationEvent>
        queryKey={HISTORY_KEY}
        fetchPage={listAuthorizationHistory}
        caption="Authorization history"
        rowKey={(event) => event.id}
        columns={columns}
        defaultSort={{ field: "occurred_at", order: "desc" }}
        filters={filters}
        emptyTitle="Nothing recorded yet"
        emptyDescription="Changes to roles, accounts and sessions will appear here."
      />
    </div>
  );
}
