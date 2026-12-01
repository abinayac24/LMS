import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Plus } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router";

import { deleteRole, listRoles, type PlatformRole } from "@/api/platform";
import { useAuth } from "@/auth/AuthProvider";
import { can } from "@/auth/permissions";
import { ConfirmDialog } from "@/components/shared/ConfirmDialog";
import { DataTable, type Column, type FilterDefinition } from "@/components/shared/DataTable";
import { useNotify } from "@/components/shared/Notifications";
import { PageHeader } from "@/components/shared/PageHeader";
import { describeError } from "@/components/shared/States";
import { buttonVariants } from "@/components/ui/button";
import { Badge } from "@/components/ui/primitives";
import { formatDate } from "@/lib/format";
import { ROLE_ERROR_MESSAGES, ROLES_KEY } from "@/modules/roles/queries";

const TYPE_OPTIONS = [
  { value: "true", label: "System" },
  { value: "false", label: "Custom" },
] as const;

export function RolesPage() {
  const { permissions } = useAuth();
  const notify = useNotify();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [deleting, setDeleting] = useState<PlatformRole | null>(null);
  const remove = useMutation({ mutationFn: (role: PlatformRole) => deleteRole(role.id) });

  const columns: Array<Column<PlatformRole>> = [
    {
      id: "name",
      header: "Role",
      sortField: "name",
      cell: (role) => (
        <div>
          <Link to={`/roles/${role.id}`} className="font-medium text-primary hover:underline">
            {role.name}
          </Link>
          <p className="text-xs text-muted-foreground">{role.code}</p>
        </div>
      ),
    },
    {
      id: "type",
      header: "Type",
      cell: (role) => (
        <Badge tone={role.is_system ? "neutral" : "info"}>
          {role.is_system ? "System" : "Custom"}
        </Badge>
      ),
    },
    { id: "permissions", header: "Permissions", cell: (role) => role.permission_count },
    { id: "holders", header: "Active holders", cell: (role) => role.active_assignment_count },
    {
      id: "created",
      header: "Created",
      sortField: "created_at",
      cell: (role) => formatDate(role.created_at),
    },
  ];

  const filters: FilterDefinition[] = [
    { param: "is_system", label: "Type", options: TYPE_OPTIONS },
  ];

  async function confirmDelete() {
    if (!deleting) {
      return;
    }
    try {
      await remove.mutateAsync(deleting);
      void queryClient.invalidateQueries({ queryKey: ROLES_KEY });
      notify({ title: "Role deleted", description: `${deleting.name} was removed.` });
    } catch (error) {
      notify({
        tone: "error",
        title: "Could not delete the role",
        description: describeError(error, ROLE_ERROR_MESSAGES),
      });
      throw error;
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Roles"
        description="System roles are fixed. Custom roles bundle permissions for platform staff."
        actions={
          <>
            {can(permissions, "role.view_all") ? (
              <Link to="/permissions" className={buttonVariants({ variant: "outline" })}>
                Permission catalog
              </Link>
            ) : null}
            {can(permissions, "audit_event.view_all") ? (
              <Link to="/authorization-history" className={buttonVariants({ variant: "outline" })}>
                Authorization history
              </Link>
            ) : null}
            {can(permissions, "role.create") ? (
              <Link to="/roles/new" className={buttonVariants()}>
                <Plus className="size-4" aria-hidden="true" />
                Create role
              </Link>
            ) : null}
          </>
        }
      />
      <DataTable<PlatformRole>
        queryKey={ROLES_KEY}
        fetchPage={listRoles}
        caption="Platform roles"
        rowKey={(role) => role.id}
        columns={columns}
        defaultSort={{ field: "name", order: "asc" }}
        search={{
          param: "q",
          label: "Search by name or code",
          placeholder: "At least 2 characters",
          minLength: 2,
        }}
        filters={filters}
        emptyTitle="No roles match"
        emptyDescription="Try a different search or filter."
        rowActions={(role) => {
          const actions = [
            { label: "View details", onSelect: () => navigate(`/roles/${role.id}`) },
          ];
          if (!role.is_system && can(permissions, "role.update")) {
            actions.push({
              label: "Edit role",
              onSelect: () => navigate(`/roles/${role.id}/edit`),
            });
          }
          if (!role.is_system && can(permissions, "role.delete")) {
            actions.push({ label: "Delete role", onSelect: () => setDeleting(role) });
          }
          return actions;
        }}
      />
      <ConfirmDialog
        open={deleting !== null}
        onOpenChange={(open) => !open && setDeleting(null)}
        title="Delete this role?"
        description={`${deleting?.name ?? "This role"} will be removed. It can only be deleted while nobody holds it.`}
        confirmLabel="Delete role"
        destructive
        onConfirm={confirmDelete}
      />
    </div>
  );
}
