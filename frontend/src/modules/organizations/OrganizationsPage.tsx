import { Building, Plus } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router";

import { listOrganizations, type OrganizationListItem } from "@/api/platform";
import { useAuth } from "@/auth/AuthProvider";
import { can } from "@/auth/permissions";
import { ConfirmDialog } from "@/components/shared/ConfirmDialog";
import {
  DataTable,
  type Column,
  type FilterDefinition,
  type RowAction,
} from "@/components/shared/DataTable";
import { useNotify } from "@/components/shared/Notifications";
import { PageHeader } from "@/components/shared/PageHeader";
import { describeError } from "@/components/shared/States";
import { StatusBadge } from "@/components/shared/StatusBadge";
import { buttonVariants } from "@/components/ui/button";
import { Badge } from "@/components/ui/primitives";
import { formatDate } from "@/lib/format";
import {
  ORGANIZATIONS_KEY,
  useActivateOrganization,
  useSuspendOrganization,
} from "@/modules/organizations/queries";

const STATUS_FILTERS: readonly FilterDefinition[] = [
  {
    param: "status",
    label: "Status",
    options: [
      { value: "ACTIVE", label: "Active" },
      { value: "SUSPENDED", label: "Suspended" },
    ],
  },
];

const SUSPEND_REASONS = [
  { value: "terms_violation", label: "Terms of service violation" },
  { value: "non_payment", label: "Non-payment / billing delinquent" },
  { value: "customer_request", label: "Customer requested temporary suspension" },
  { value: "security_concern", label: "Security concern or breach investigation" },
  { value: "other", label: "Other administrative reason" },
] as const;

const ACTIVATE_REASONS = [
  { value: "payment_received", label: "Payment received / account in good standing" },
  { value: "customer_request", label: "Customer requested reactivation" },
  { value: "investigation_cleared", label: "Security investigation cleared" },
  { value: "other", label: "Other administrative reason" },
] as const;

export function OrganizationsPage() {
  const navigate = useNavigate();
  const { permissions } = useAuth();
  const notify = useNotify();

  const canCreate = can(permissions, "organization.create");
  const canUpdate = can(permissions, "organization.update");
  const canManage = can(permissions, "organization.manage");

  const [pendingAction, setPendingAction] = useState<{
    org: OrganizationListItem;
    type: "suspend" | "activate";
  } | null>(null);

  const suspendMutation = useSuspendOrganization(pendingAction?.org.id ?? "");
  const activateMutation = useActivateOrganization(pendingAction?.org.id ?? "");

  const handleConfirmAction = async (reason: string | null) => {
    if (!pendingAction) return;
    const { org, type } = pendingAction;
    try {
      if (type === "suspend") {
        await suspendMutation.mutateAsync(reason || "administrative");
        notify({
          tone: "success",
          title: "Organization suspended",
          description: `"${org.name}" has been suspended.`,
        });
      } else {
        await activateMutation.mutateAsync(reason || "administrative");
        notify({
          tone: "success",
          title: "Organization activated",
          description: `"${org.name}" has been reactivated.`,
        });
      }
      setPendingAction(null);
    } catch (err) {
      notify({
        tone: "error",
        title: `Failed to ${type} organization`,
        description: describeError(err),
      });
    }
  };

  const columns: readonly Column<OrganizationListItem>[] = [
    {
      id: "name",
      header: "Organization",
      sortField: "name",
      cell: (org) => (
        <div className="flex items-center gap-3">
          <div className="flex size-9 items-center justify-center rounded-lg bg-primary/10 text-primary">
            <Building className="size-4" />
          </div>
          <div>
            <Link
              to={`/organizations/${org.id}`}
              className="font-medium text-foreground hover:text-primary hover:underline"
            >
              {org.name}
            </Link>
            <p className="font-mono text-xs text-muted-foreground">{org.code}</p>
          </div>
        </div>
      ),
    },
    {
      id: "type",
      header: "Type",
      sortField: "type",
      cell: (org) => <Badge tone="neutral">{org.type.replace(/_/g, " ")}</Badge>,
    },
    {
      id: "workspaces",
      header: "Workspaces",
      cell: (org) => (
        <span className="text-sm text-foreground">
          {org.active_workspaces} of {org.max_workspaces}
        </span>
      ),
    },
    {
      id: "status",
      header: "Status",
      sortField: "status",
      cell: (org) => <StatusBadge status={org.status} />,
    },
    {
      id: "created_at",
      header: "Created",
      sortField: "created_at",
      cell: (org) => (
        <span className="text-sm text-muted-foreground">{formatDate(org.created_at)}</span>
      ),
    },
  ];

  const rowActions = (org: OrganizationListItem): RowAction[] => {
    const actions: RowAction[] = [
      {
        label: "View details",
        onSelect: () => {
          navigate(`/organizations/${org.id}`);
        },
      },
    ];

    if (canUpdate) {
      actions.push({
        label: "Edit profile",
        onSelect: () => {
          navigate(`/organizations/${org.id}/edit`);
        },
      });
    }

    if (canManage) {
      if (org.status === "ACTIVE") {
        actions.push({
          label: "Suspend organization",
          destructive: true,
          onSelect: () => setPendingAction({ org, type: "suspend" }),
        });
      } else if (org.status === "SUSPENDED") {
        actions.push({
          label: "Activate organization",
          onSelect: () => setPendingAction({ org, type: "activate" }),
        });
      }
    }

    return actions;
  };

  return (
    <div className="space-y-6">
      {pendingAction ? (
        <ConfirmDialog
          open={Boolean(pendingAction)}
          onOpenChange={(open) => {
            if (!open) setPendingAction(null);
          }}
          title={
            pendingAction.type === "suspend"
              ? `Suspend ${pendingAction.org.name}?`
              : `Activate ${pendingAction.org.name}?`
          }
          description={
            pendingAction.type === "suspend"
              ? "Suspending this organization blocks all tenant workspaces and prevents tenant logins. Super Admin access remains unaffected."
              : "Activating this organization restores workspace access and permits tenant members to log in."
          }
          confirmLabel={
            pendingAction.type === "suspend" ? "Suspend organization" : "Activate organization"
          }
          destructive={pendingAction.type === "suspend"}
          reasons={pendingAction.type === "suspend" ? SUSPEND_REASONS : ACTIVATE_REASONS}
          onConfirm={handleConfirmAction}
        />
      ) : null}

      <PageHeader
        title="Organizations"
        description="Customer tenant organizations and workspaces."
        actions={
          canCreate ? (
            <Link
              to="/organizations/new"
              className={buttonVariants({ variant: "default", size: "default" })}
            >
              <Plus className="size-4" />
              New Organization
            </Link>
          ) : null
        }
      />

      <DataTable<OrganizationListItem>
        queryKey={ORGANIZATIONS_KEY}
        caption="Organizations list"
        columns={columns}
        rowKey={(org) => org.id}
        fetchPage={listOrganizations}
        defaultSort={{ field: "created_at", order: "desc" }}
        search={{
          param: "q",
          label: "Search by name or code",
          placeholder: "Search organizations by name or code...",
        }}
        filters={STATUS_FILTERS}
        rowActions={rowActions}
        emptyTitle="No organizations found"
        emptyDescription="Get started by creating a new customer organization."
      />
    </div>
  );
}
