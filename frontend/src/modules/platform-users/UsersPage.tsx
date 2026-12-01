import { useMutation, useQueryClient } from "@tanstack/react-query";
import { UserPlus } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router";

import {
  listUsers,
  reactivateUser,
  suspendUser,
  SUSPEND_REASONS,
  type PlatformUser,
  type SuspendReason,
} from "@/api/platform";
import { useAuth, useCurrentUser } from "@/auth/AuthProvider";
import { can } from "@/auth/permissions";
import { ConfirmDialog } from "@/components/shared/ConfirmDialog";
import { DataTable, type Column, type FilterDefinition } from "@/components/shared/DataTable";
import { useNotify } from "@/components/shared/Notifications";
import { PageHeader } from "@/components/shared/PageHeader";
import { describeError } from "@/components/shared/States";
import { StatusBadge } from "@/components/shared/StatusBadge";
import { Badge } from "@/components/ui/primitives";
import { buttonVariants, Button } from "@/components/ui/button";
import { formatDate } from "@/lib/format";
import { InviteUserDialog } from "@/modules/platform-users/InviteUserDialog";
import { USERS_KEY, useRoleOptions } from "@/modules/platform-users/queries";

const STATUS_OPTIONS = [
  { value: "ACTIVE", label: "Active" },
  { value: "SUSPENDED", label: "Suspended" },
  { value: "INVITED", label: "Invited" },
  { value: "DEACTIVATED", label: "Deactivated" },
] as const;

type Pending = { user: PlatformUser; action: "suspend" | "reactivate" };

export function UsersPage() {
  const me = useCurrentUser();
  const { permissions } = useAuth();
  const notify = useNotify();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const roles = useRoleOptions(can(permissions, "role.view_all"));
  const [inviting, setInviting] = useState(false);
  const [pending, setPending] = useState<Pending | null>(null);

  const canManage = can(permissions, "user.update");
  const change = useMutation({
    mutationFn: ({ user, action, reason }: Pending & { reason: SuspendReason }) =>
      (action === "suspend" ? suspendUser : reactivateUser)(user.id, reason),
  });

  const columns: Array<Column<PlatformUser>> = [
    {
      id: "name",
      header: "Name",
      sortField: "full_name",
      cell: (user) => (
        <div>
          <Link
            to={`/platform-users/${user.id}`}
            className="font-medium text-primary hover:underline"
          >
            {user.full_name}
          </Link>
          <p className="text-xs text-muted-foreground">{user.email}</p>
        </div>
      ),
    },
    {
      id: "status",
      header: "Status",
      sortField: "status",
      cell: (user) => <StatusBadge status={user.status} />,
    },
    {
      id: "roles",
      header: "Roles",
      cell: (user) =>
        user.roles.length ? (
          <div className="flex flex-wrap gap-1">
            {user.roles.map((role) => (
              <Badge key={role.assignment_id} tone={role.status === "ACTIVE" ? "info" : "warning"}>
                {role.name}
                {role.status === "ACTIVE" ? "" : ` (${role.status.toLowerCase()})`}
              </Badge>
            ))}
          </div>
        ) : (
          <span className="text-muted-foreground">No role</span>
        ),
    },
    {
      id: "created",
      header: "Created",
      sortField: "created_at",
      cell: (user) => formatDate(user.created_at),
    },
  ];

  const filters: FilterDefinition[] = [
    { param: "status", label: "Status", options: STATUS_OPTIONS },
  ];
  if (roles.data) {
    filters.push({
      param: "role_id",
      label: "Role",
      options: roles.data.items.map((role) => ({ value: role.id, label: role.name })),
    });
  }

  async function confirm(reason: string | null) {
    if (!pending || !reason) {
      return;
    }
    const { user, action } = pending;
    try {
      await change.mutateAsync({ user, action, reason: reason as SuspendReason });
      void queryClient.invalidateQueries({ queryKey: USERS_KEY });
      notify({
        title: action === "suspend" ? "Account suspended" : "Account reactivated",
        description:
          action === "suspend"
            ? "Their sessions were ended and they lose access on their next request."
            : "They can sign in again.",
      });
    } catch (error) {
      notify({
        tone: "error",
        title:
          action === "suspend"
            ? "Could not suspend the account"
            : "Could not reactivate the account",
        description: describeError(error, {
          ESCALATION_DENIED:
            "You cannot act on an account that holds more permissions than you do.",
          CANNOT_CHANGE_OWN_ACCOUNT: "You cannot change your own account.",
          LAST_FULL_AUTHORITY:
            "At least one active account must keep full administrative authority.",
        }),
      });
      throw error;
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Platform users"
        description="Staff accounts that administer the platform. These are separate from tenant users."
        actions={
          <>
            {can(permissions, "invitation.view_all") ? (
              <Link
                to="/platform-users/invitations"
                className={buttonVariants({ variant: "outline" })}
              >
                Invitations
              </Link>
            ) : null}
            {can(permissions, "invitation.create") ? (
              <Button onClick={() => setInviting(true)}>
                <UserPlus className="size-4" aria-hidden="true" />
                Invite user
              </Button>
            ) : null}
          </>
        }
      />
      <DataTable<PlatformUser>
        queryKey={USERS_KEY}
        fetchPage={listUsers}
        caption="Platform users"
        rowKey={(user) => user.id}
        columns={columns}
        defaultSort={{ field: "created_at", order: "desc" }}
        search={{
          param: "q",
          label: "Search by name or email",
          placeholder: "At least 2 characters",
          minLength: 2,
        }}
        filters={filters}
        emptyTitle="No platform users match"
        emptyDescription="Try a different search or filter, or invite someone."
        rowActions={(user) => {
          const actions = [
            { label: "View details", onSelect: () => navigate(`/platform-users/${user.id}`) },
          ];
          if (canManage && user.id !== me.user_id) {
            if (user.status === "ACTIVE") {
              actions.push({
                label: "Suspend account",
                onSelect: () => setPending({ user, action: "suspend" }),
              });
            } else if (user.status === "SUSPENDED") {
              actions.push({
                label: "Reactivate account",
                onSelect: () => setPending({ user, action: "reactivate" }),
              });
            }
          }
          return actions;
        }}
      />
      <InviteUserDialog open={inviting} onOpenChange={setInviting} />
      <ConfirmDialog
        open={pending !== null}
        onOpenChange={(open) => !open && setPending(null)}
        title={pending?.action === "suspend" ? "Suspend this account?" : "Reactivate this account?"}
        description={
          pending?.action === "suspend"
            ? `${pending.user.full_name} will be signed out everywhere and lose access on their next request.`
            : `${pending?.user.full_name ?? "This person"} will be able to sign in again.`
        }
        confirmLabel={pending?.action === "suspend" ? "Suspend account" : "Reactivate account"}
        destructive={pending?.action === "suspend"}
        reasons={SUSPEND_REASONS}
        onConfirm={confirm}
      />
    </div>
  );
}
