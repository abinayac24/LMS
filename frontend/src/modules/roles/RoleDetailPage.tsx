import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router";

import { deleteRole, getRole } from "@/api/platform";
import { useAuth } from "@/auth/AuthProvider";
import { can } from "@/auth/permissions";
import { ConfirmDialog } from "@/components/shared/ConfirmDialog";
import { useNotify } from "@/components/shared/Notifications";
import { PageHeader } from "@/components/shared/PageHeader";
import { describeError, ErrorState, LoadingState } from "@/components/shared/States";
import { buttonVariants, Button } from "@/components/ui/button";
import { Badge, Card } from "@/components/ui/primitives";
import { formatDateTime } from "@/lib/format";
import {
  actionLabel,
  resourceLabel,
  ROLE_ERROR_MESSAGES,
  ROLE_KEY,
  ROLES_KEY,
} from "@/modules/roles/queries";

export function RoleDetailPage() {
  const { roleId = "" } = useParams();
  const { permissions } = useAuth();
  const notify = useNotify();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [deleting, setDeleting] = useState(false);

  const query = useQuery({
    queryKey: [...ROLE_KEY, roleId],
    queryFn: () => getRole(roleId),
    enabled: Boolean(roleId),
  });
  const remove = useMutation({ mutationFn: () => deleteRole(roleId) });

  if (query.isPending) {
    return <LoadingState label="Loading the role…" rows={4} />;
  }
  if (query.isError) {
    return <ErrorState error={query.error} onRetry={() => void query.refetch()} />;
  }
  const role = query.data;
  const editable = !role.is_system;
  const groups = new Map<string, string[]>();
  for (const code of role.permissions) {
    const resource = code.split(".")[0] ?? code;
    groups.set(resource, [...(groups.get(resource) ?? []), code]);
  }

  async function confirmDelete() {
    try {
      await remove.mutateAsync();
      void queryClient.invalidateQueries({ queryKey: ROLES_KEY });
      void queryClient.invalidateQueries({ queryKey: ROLE_KEY });
      notify({ title: "Role deleted", description: `${role.name} was removed.` });
      navigate("/roles", { replace: true });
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
      <Link
        to="/roles"
        className="inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="size-4" aria-hidden="true" />
        All roles
      </Link>
      <PageHeader
        title={role.name}
        description={role.description ?? "No description."}
        actions={
          <>
            <Badge tone={role.is_system ? "neutral" : "info"}>
              {role.is_system ? "System role" : "Custom role"}
            </Badge>
            {editable && can(permissions, "role.update") ? (
              <Link
                to={`/roles/${role.id}/edit`}
                className={buttonVariants({ variant: "outline" })}
              >
                Edit role
              </Link>
            ) : null}
            {editable && can(permissions, "role.delete") ? (
              <Button variant="destructive" onClick={() => setDeleting(true)}>
                Delete role
              </Button>
            ) : null}
          </>
        }
      />
      {role.is_system ? (
        <p className="text-sm text-muted-foreground">
          System roles are part of the platform and cannot be changed or deleted.
        </p>
      ) : null}
      <Card className="p-4">
        <dl className="grid gap-3 text-sm sm:grid-cols-4">
          <div>
            <dt className="text-muted-foreground">Code</dt>
            <dd className="font-mono">{role.code}</dd>
          </div>
          <div>
            <dt className="text-muted-foreground">Active holders</dt>
            <dd>{role.active_assignment_count}</dd>
          </div>
          <div>
            <dt className="text-muted-foreground">Permissions</dt>
            <dd>{role.permission_count}</dd>
          </div>
          <div>
            <dt className="text-muted-foreground">Last changed</dt>
            <dd>{formatDateTime(role.updated_at)}</dd>
          </div>
        </dl>
      </Card>
      <section aria-labelledby="role-permissions" className="space-y-3">
        <h2 id="role-permissions" className="text-lg font-semibold">
          Permissions
        </h2>
        {role.permissions.length === 0 ? (
          <p className="text-sm text-muted-foreground">This role has no permissions yet.</p>
        ) : (
          <div className="grid gap-3 md:grid-cols-2">
            {[...groups.entries()].map(([resource, codes]) => (
              <Card key={resource} className="p-4">
                <h3 className="mb-2 text-sm font-medium">{resourceLabel(resource)}</h3>
                <ul className="space-y-1 text-sm">
                  {codes.map((code) => (
                    <li key={code} className="flex justify-between gap-2">
                      <span>{actionLabel(code.slice(resource.length + 1))}</span>
                      <span className="text-xs text-muted-foreground">{code}</span>
                    </li>
                  ))}
                </ul>
              </Card>
            ))}
          </div>
        )}
      </section>
      <ConfirmDialog
        open={deleting}
        onOpenChange={setDeleting}
        title="Delete this role?"
        description={`${role.name} will be removed. It can only be deleted while nobody holds it.`}
        confirmLabel="Delete role"
        destructive
        onConfirm={confirmDelete}
      />
    </div>
  );
}
