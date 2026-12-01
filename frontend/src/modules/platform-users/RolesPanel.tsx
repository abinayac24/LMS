import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Plus } from "lucide-react";
import { useState } from "react";

import { changeAssignment, type PlatformUserDetail, type RoleAssignment } from "@/api/platform";
import { useAuth, useCurrentUser } from "@/auth/AuthProvider";
import { can } from "@/auth/permissions";
import { ConfirmDialog } from "@/components/shared/ConfirmDialog";
import { useNotify } from "@/components/shared/Notifications";
import { describeError } from "@/components/shared/States";
import { StatusBadge } from "@/components/shared/StatusBadge";
import { Button } from "@/components/ui/button";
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
import { formatDate } from "@/lib/format";
import { AssignRoleDialog } from "@/modules/platform-users/AssignRoleDialog";
import { USER_KEY, USERS_KEY } from "@/modules/platform-users/queries";

type Change = "suspend" | "restore" | "revoke";

const COPY: Record<Change, { title: string; verb: string; done: string; destructive: boolean }> = {
  suspend: {
    title: "Suspend this role?",
    verb: "Suspend role",
    done: "Role suspended",
    destructive: true,
  },
  restore: {
    title: "Restore this role?",
    verb: "Restore role",
    done: "Role restored",
    destructive: false,
  },
  revoke: {
    title: "Revoke this role?",
    verb: "Revoke role",
    done: "Role revoked",
    destructive: true,
  },
};

export function RolesPanel({ user }: { user: PlatformUserDetail }) {
  const me = useCurrentUser();
  const { permissions } = useAuth();
  const notify = useNotify();
  const queryClient = useQueryClient();
  const [assigning, setAssigning] = useState(false);
  const [pending, setPending] = useState<{ assignment: RoleAssignment; change: Change } | null>(
    null,
  );

  const isSelf = user.id === me.user_id;
  const canAssign = can(permissions, "role_assignment.create") && !isSelf;
  const canUpdate = can(permissions, "role_assignment.update") && !isSelf;
  const canRevoke = can(permissions, "role_assignment.delete") && !isSelf;
  const held = new Set(user.roles.map((role) => role.role_id));

  const apply = useMutation({
    mutationFn: ({ assignment, change }: { assignment: RoleAssignment; change: Change }) =>
      changeAssignment(assignment.assignment_id, change),
  });

  async function confirm() {
    if (!pending) {
      return;
    }
    try {
      await apply.mutateAsync(pending);
      void queryClient.invalidateQueries({ queryKey: USER_KEY });
      void queryClient.invalidateQueries({ queryKey: USERS_KEY });
      notify({ title: COPY[pending.change].done });
    } catch (error) {
      notify({
        tone: "error",
        title: "Could not change the role",
        description: describeError(error, {
          ESCALATION_DENIED:
            "You cannot change a role that carries permissions you do not hold, or act on someone with more permissions than you.",
          LAST_FULL_AUTHORITY:
            "At least one active account must keep full administrative authority.",
          CANNOT_CHANGE_OWN_ASSIGNMENT: "You cannot change your own roles.",
          ASSIGNMENT_REVOKED: "A revoked role cannot be changed.",
        }),
      });
      throw error;
    }
  }

  const permissionsByResource = new Map<string, string[]>();
  for (const code of user.effective_permissions ?? []) {
    const [resource = code] = code.split(".");
    permissionsByResource.set(resource, [...(permissionsByResource.get(resource) ?? []), code]);
  }

  return (
    <div className="space-y-6">
      <Card>
        <div className="flex items-center justify-between gap-2 border-b border-border p-3">
          <h2 className="font-medium">Roles</h2>
          {canAssign ? (
            <Button size="sm" onClick={() => setAssigning(true)}>
              <Plus className="size-4" aria-hidden="true" />
              Assign role
            </Button>
          ) : null}
        </div>
        {isSelf ? (
          <p className="border-b border-border p-3 text-sm text-muted-foreground">
            You cannot change your own roles. Ask another administrator.
          </p>
        ) : null}
        {user.roles.length === 0 ? (
          <p className="p-4 text-sm text-muted-foreground">
            This account has no role, so it cannot use any Super Admin page.
          </p>
        ) : (
          <Table>
            <caption className="sr-only">Roles of {user.full_name}</caption>
            <TableHeader>
              <tr>
                <TableHead>Role</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Ends</TableHead>
                <TableHead>
                  <span className="sr-only">Actions</span>
                </TableHead>
              </tr>
            </TableHeader>
            <TableBody>
              {user.roles.map((role) => (
                <TableRow key={role.assignment_id}>
                  <TableCell>
                    <p className="font-medium">{role.name}</p>
                    <p className="text-xs text-muted-foreground">{role.code}</p>
                  </TableCell>
                  <TableCell>
                    <StatusBadge status={role.status} />
                  </TableCell>
                  <TableCell>
                    {role.expires_at ? formatDate(role.expires_at) : "No end date"}
                  </TableCell>
                  <TableCell className="text-right">
                    <div className="flex justify-end gap-2">
                      {role.status === "ACTIVE" && canUpdate ? (
                        <Button
                          size="sm"
                          variant="outline"
                          aria-label={`Suspend ${role.name}`}
                          onClick={() => setPending({ assignment: role, change: "suspend" })}
                        >
                          Suspend
                        </Button>
                      ) : null}
                      {role.status === "SUSPENDED" && canUpdate ? (
                        <Button
                          size="sm"
                          variant="outline"
                          aria-label={`Restore ${role.name}`}
                          onClick={() => setPending({ assignment: role, change: "restore" })}
                        >
                          Restore
                        </Button>
                      ) : null}
                      {canRevoke ? (
                        <Button
                          size="sm"
                          variant="outline"
                          aria-label={`Revoke ${role.name}`}
                          onClick={() => setPending({ assignment: role, change: "revoke" })}
                        >
                          Revoke
                        </Button>
                      ) : null}
                    </div>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </Card>

      <Card className="p-4">
        <h2 className="font-medium">What this account can do now</h2>
        {user.effective_permissions === null ? (
          <p className="mt-2 text-sm text-muted-foreground">
            You do not have permission to view role assignments, so the effective permissions are
            not shown.
          </p>
        ) : user.effective_permissions.length === 0 ? (
          <p className="mt-2 text-sm text-muted-foreground">No permissions right now.</p>
        ) : (
          <div className="mt-3 space-y-3">
            <p className="text-sm text-muted-foreground">
              {user.effective_permissions.length} permissions from active roles.
            </p>
            {[...permissionsByResource.entries()].map(([resource, codes]) => (
              <div key={resource}>
                <p className="text-xs font-medium tracking-wide text-muted-foreground uppercase">
                  {resource.replace(/_/g, " ")}
                </p>
                <div className="mt-1 flex flex-wrap gap-1">
                  {codes.map((code) => (
                    <Badge key={code}>{code}</Badge>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>

      <AssignRoleDialog
        open={assigning}
        onOpenChange={setAssigning}
        userId={user.id}
        userName={user.full_name}
        held={held}
      />
      <ConfirmDialog
        open={pending !== null}
        onOpenChange={(open) => !open && setPending(null)}
        title={pending ? COPY[pending.change].title : ""}
        description={
          pending
            ? `${pending.assignment.name} for ${user.full_name}. Access changes on their next request.`
            : ""
        }
        confirmLabel={pending ? COPY[pending.change].verb : "Confirm"}
        destructive={pending ? COPY[pending.change].destructive : false}
        onConfirm={confirm}
      />
    </div>
  );
}
