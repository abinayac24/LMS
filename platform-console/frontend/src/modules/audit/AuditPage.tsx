import { useQuery } from "@tanstack/react-query";
import { Download } from "lucide-react";
import { useMemo, useState } from "react";
import { useSearchParams } from "react-router";

import {
  downloadAuditCsv,
  listAuditActions,
  listAuditEvents,
  listAuditResourceTypes,
  listOrganizations,
  type AuditEntry,
} from "@/api/platform";
import { DataTable, type Column, type FilterDefinition } from "@/components/shared/DataTable";
import { useNotify } from "@/components/shared/Notifications";
import { PageHeader } from "@/components/shared/PageHeader";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/primitives";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { formatDateTime } from "@/lib/format";

export const AUDIT_KEY = ["audit-events"] as const;

// Plain wording for the events that matter most to a finance review; anything else is humanised
// ("plan.created" -> "Plan created").
const ACTION_LABELS: Record<string, string> = {
  "invoice.created": "Invoice drafted",
  "invoice.updated": "Invoice edited",
  "invoice.issued": "Invoice issued",
  "invoice.voided": "Invoice voided",
  "payment.recorded": "Payment recorded",
  "payment.reversed": "Payment reversed",
  "billing.settings_changed": "Billing settings changed",
  "plan_request.created": "Plan request sent",
  "plan_request.approved": "Plan request approved",
  "plan_request.rejected": "Plan request rejected",
  "plan_request.cancelled": "Plan request cancelled",
  "plan_request.withdrawn": "Plan request withdrawn (invoice voided)",
  "subscription.plan_assigned": "Plan assigned",
  "subscription.plan_changed": "Plan changed",
  "subscription.renewed": "Plan renewed",
  "subscription.extended": "Term extended",
  "subscription.suspended": "Plan suspended",
  "subscription.reactivated": "Plan reactivated",
  "subscription.cancelled": "Plan cancelled",
  "subscription.grace_changed": "Grace period changed",
  "subscription.enforcement_changed": "Enforcement mode changed",
  "platform.default_grace_changed": "Default grace period changed",
  "audit.exported": "Audit trail exported",
};

export function actionLabel(action: string): string {
  const known = ACTION_LABELS[action];
  if (known) {
    return known;
  }
  const text = action.replace(/[._]/g, " ");
  return text.charAt(0).toUpperCase() + text.slice(1);
}

const RESOURCE_LABELS: Record<string, string> = {
  organization: "Institution",
  plan: "Plan",
  plan_request: "Plan request",
  invoice: "Invoice or payment",
  subscription: "Subscription",
  billing_settings: "Billing settings",
  platform_settings: "Platform settings",
  email_settings: "Email settings",
  customer_profile: "Customer profile",
  role: "Role",
  role_assignment: "Role assignment",
  user: "Platform user",
  invitation: "Invitation",
  session: "Session",
  audit_events: "Audit trail",
};

function resourceLabel(type: string): string {
  return RESOURCE_LABELS[type] ?? actionLabel(type);
}

function valuesText(values: Record<string, unknown> | null): string {
  if (!values || Object.keys(values).length === 0) {
    return "—";
  }
  return Object.entries(values)
    .map(([key, value]) => `${key.replace(/_/g, " ")}: ${String(value)}`)
    .join("\n");
}

type Tone = "neutral" | "success" | "warning" | "danger" | "info";

// A short group name and colour for the first part of an action ("invoice.issued" -> Billing).
function actionGroup(action: string): { label: string; tone: Tone } {
  const head = action.split(".")[0] ?? "";
  if (["invoice", "payment", "billing", "purchase"].includes(head)) {
    return { label: "Billing", tone: "info" };
  }
  if (["subscription", "plan", "plan_request"].includes(head)) {
    return { label: "Plan", tone: "neutral" };
  }
  if (["license", "override"].includes(head)) {
    return { label: "License", tone: "warning" };
  }
  if (["auth", "session", "user", "role", "invitation"].includes(head)) {
    return { label: "Access", tone: "neutral" };
  }
  if (action.endsWith("_denied") || action.endsWith(".failed")) {
    return { label: "Refused", tone: "danger" };
  }
  return { label: "Other", tone: "neutral" };
}

function initialsOf(name: string | null): string {
  const parts = (name ?? "").trim().split(/\s+/).filter(Boolean);
  return parts.length === 0
    ? "S"
    : parts
        .slice(0, 2)
        .map((p) => p.charAt(0).toUpperCase())
        .join("");
}

// "plan: Professional · status: active" from the after values (first three).
function changeSummary(values: Record<string, unknown> | null): string {
  if (!values) {
    return "—";
  }
  const parts = Object.entries(values)
    .filter(([, v]) => v !== null && typeof v !== "object")
    .slice(0, 3)
    .map(([k, v]) => `${k.replace(/_/g, " ")}: ${String(v)}`);
  return parts.length === 0 ? "—" : parts.join(" · ");
}

// Institution names for the rows on screen (one list call, cached).
function useOrganizationNames(): Record<string, string> {
  const query = useQuery({
    queryKey: ["audit-organization-names"],
    queryFn: () => listOrganizations({ page_size: 100 }),
    staleTime: 60_000,
  });
  return useMemo(
    () => Object.fromEntries((query.data?.items ?? []).map((org) => [org.id, org.name])),
    [query.data],
  );
}

// `organizationId` turns the page into one institution's timeline (used on its detail page).
export function AuditPage({
  organizationId,
  description,
}: { organizationId?: string; description?: string } = {}) {
  const [selected, setSelected] = useState<AuditEntry | null>(null);
  const [exporting, setExporting] = useState(false);
  const [searchParams] = useSearchParams();
  const notify = useNotify();
  const organizations = useOrganizationNames();
  const resourceTypes = useQuery({
    queryKey: [...AUDIT_KEY, "resource-types"],
    queryFn: listAuditResourceTypes,
    staleTime: 60_000,
  });
  const actions = useQuery({
    queryKey: [...AUDIT_KEY, "actions"],
    queryFn: listAuditActions,
    staleTime: 60_000,
  });

  const filters: FilterDefinition[] = [
    {
      param: "action",
      label: "Action",
      options: (actions.data ?? []).map((a) => ({ value: a, label: actionLabel(a) })),
    },
    {
      param: "resource_type",
      label: "Record type",
      options: (resourceTypes.data ?? []).map((t) => ({ value: t, label: resourceLabel(t) })),
    },
    ...(organizationId
      ? []
      : [
          {
            param: "organization_id",
            label: "Institution",
            options: Object.entries(organizations).map(([value, label]) => ({ value, label })),
          },
        ]),
  ];

  async function exportCsv() {
    setExporting(true);
    try {
      const { blob, partial } = await downloadAuditCsv({
        action: searchParams.get("action"),
        resource_type: searchParams.get("resource_type"),
        organization_id: organizationId ?? searchParams.get("organization_id"),
      });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "audit-trail.csv";
      link.click();
      URL.revokeObjectURL(url);
      notify({
        title: "Audit trail exported",
        description: partial
          ? "The file holds the newest 10,000 entries. Narrow the filters to export the rest."
          : "The file holds every entry that matches the filters.",
        tone: partial ? "info" : "success",
      });
    } catch {
      notify({ title: "The export failed", description: "Try again in a moment.", tone: "error" });
    } finally {
      setExporting(false);
    }
  }

  const whenColumn: Column<AuditEntry> = {
    id: "when",
    header: "When",
    sortField: "occurred_at",
    cell: (entry) =>
      organizationId ? (
        <span className="block tabular-nums">
          <span className="block font-medium">
            {new Date(entry.occurred_at).toLocaleDateString(undefined, {
              day: "2-digit",
              month: "short",
              year: "numeric",
            })}
          </span>
          <span className="block text-xs text-muted-foreground">
            {new Date(entry.occurred_at).toLocaleTimeString(undefined, {
              hour: "2-digit",
              minute: "2-digit",
              hour12: false,
            })}
          </span>
        </span>
      ) : (
        formatDateTime(entry.occurred_at)
      ),
  };
  const actionColumn: Column<AuditEntry> = {
    id: "action",
    header: "Action",
    sortField: "action",
    cell: (entry) => {
      if (!organizationId) {
        return actionLabel(entry.action);
      }
      const group = actionGroup(entry.action);
      return (
        <span className="flex flex-wrap items-center gap-2">
          <span className="font-medium">{actionLabel(entry.action)}</span>
          <Badge tone={group.tone}>{group.label}</Badge>
        </span>
      );
    },
  };
  const byColumn: Column<AuditEntry> = {
    id: "by",
    header: "Done by",
    cell: (entry) =>
      organizationId ? (
        <span className="flex items-center gap-2">
          <span
            className="flex size-7 shrink-0 items-center justify-center rounded-full bg-muted text-xs font-semibold"
            aria-hidden="true"
          >
            {initialsOf(entry.actor_name)}
          </span>
          {entry.actor_name ?? <span className="text-muted-foreground">System</span>}
        </span>
      ) : (
        (entry.actor_name ?? <span className="text-muted-foreground">System or unknown</span>)
      ),
  };
  const summaryColumn: Column<AuditEntry> = {
    id: "summary",
    header: "What changed",
    cell: (entry) => (
      <span className="block max-w-md truncate text-sm text-muted-foreground">
        {changeSummary(entry.after_values)}
      </span>
    ),
  };
  const institutionColumn: Column<AuditEntry> = {
    id: "institution",
    header: "Institution",
    cell: (entry) =>
      entry.organization_id ? (
        (organizations[entry.organization_id] ?? (
          <span className="text-muted-foreground">Unknown</span>
        ))
      ) : (
        <span className="text-muted-foreground">—</span>
      ),
  };
  const detailsColumn: Column<AuditEntry> = {
    id: "details",
    header: "",
    cell: (entry) => (
      <Button variant="outline" size="sm" onClick={() => setSelected(entry)}>
        Details
      </Button>
    ),
  };
  // One institution's timeline drops the (always identical) Institution column and adds a summary.
  const columns: Array<Column<AuditEntry>> = organizationId
    ? [whenColumn, actionColumn, byColumn, summaryColumn, detailsColumn]
    : [whenColumn, actionColumn, byColumn, institutionColumn, detailsColumn];

  return (
    <div className={organizationId ? "space-y-3" : "space-y-6"}>
      {organizationId ? null : (
        <PageHeader
          title="Audit Management"
          description="Who did what, and when, across the console. Entries are written with the change itself and cannot be edited or deleted."
          actions={
            <Button variant="outline" onClick={() => void exportCsv()} disabled={exporting}>
              <Download className="size-4" aria-hidden="true" />
              {exporting ? "Exporting" : "Export CSV"}
            </Button>
          }
        />
      )}
      {organizationId ? (
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0">
            <h2 id="org-audit-heading" className="text-lg font-semibold">
              Audit log
            </h2>
            {description ? <p className="text-sm text-muted-foreground">{description}</p> : null}
          </div>
          <Button variant="outline" onClick={() => void exportCsv()} disabled={exporting}>
            <Download className="size-4" aria-hidden="true" />
            {exporting ? "Exporting" : "Export CSV"}
          </Button>
        </div>
      ) : null}
      <DataTable<AuditEntry>
        queryKey={organizationId ? [...AUDIT_KEY, organizationId] : AUDIT_KEY}
        fetchPage={listAuditEvents}
        fixedParams={organizationId ? { organization_id: organizationId } : undefined}
        caption="Audit trail"
        rowKey={(entry) => entry.id}
        columns={columns}
        defaultSort={{ field: "occurred_at", order: "desc" }}
        filters={filters}
        emptyTitle="Nothing recorded yet"
        emptyDescription="Changes made in the console will appear here."
      />
      <Dialog open={selected !== null} onOpenChange={(open) => !open && setSelected(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>{selected ? actionLabel(selected.action) : ""}</DialogTitle>
            <DialogDescription>
              {selected
                ? `${formatDateTime(selected.occurred_at)} · ${selected.actor_name ?? "System or unknown"}`
                : ""}
            </DialogDescription>
          </DialogHeader>
          {selected ? (
            <dl className="space-y-3 text-sm">
              <div>
                <dt className="font-medium">Record</dt>
                <dd className="text-muted-foreground">
                  {resourceLabel(selected.resource_type)}
                  {selected.organization_id && organizations[selected.organization_id]
                    ? ` · ${organizations[selected.organization_id]}`
                    : ""}
                </dd>
              </div>
              {selected.reason ? (
                <div>
                  <dt className="font-medium">Reason</dt>
                  <dd className="text-muted-foreground">{selected.reason.replace(/_/g, " ")}</dd>
                </div>
              ) : null}
              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <dt className="font-medium">Before</dt>
                  <dd className="whitespace-pre-wrap text-muted-foreground">
                    {valuesText(selected.before_values)}
                  </dd>
                </div>
                <div>
                  <dt className="font-medium">After</dt>
                  <dd className="whitespace-pre-wrap text-muted-foreground">
                    {valuesText(selected.after_values)}
                  </dd>
                </div>
              </div>
              <div>
                <dt className="font-medium">Request</dt>
                <dd className="font-mono text-xs text-muted-foreground">
                  {selected.request_id ?? "—"}
                </dd>
              </div>
            </dl>
          ) : null}
        </DialogContent>
      </Dialog>
    </div>
  );
}
