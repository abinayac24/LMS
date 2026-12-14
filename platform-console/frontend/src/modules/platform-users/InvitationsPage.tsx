import { useMutation, useQueryClient } from "@tanstack/react-query";
import { UserPlus } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";

import {
  listInvitations,
  resendInvitation,
  revokeInvitation,
  type Invitation,
} from "@/api/platform";
import { useAuth } from "@/auth/AuthProvider";
import { can } from "@/auth/permissions";
import { ConfirmDialog } from "@/components/shared/ConfirmDialog";
import { DataTable, type Column } from "@/components/shared/DataTable";
import { useNotify } from "@/components/shared/Notifications";
import { PageHeader } from "@/components/shared/PageHeader";
import { describeError } from "@/components/shared/States";
import { StatusBadge } from "@/components/shared/StatusBadge";
import { Button, buttonVariants } from "@/components/ui/button";
import { formatDateTime } from "@/lib/format";
import { newIdempotencyKey } from "@/lib/idempotency";
import { InviteUserDialog } from "@/modules/platform-users/InviteUserDialog";
import { INVITATIONS_KEY, useRoleOptions } from "@/modules/platform-users/queries";

const STATUS_OPTIONS = [
  { value: "PENDING", label: "Pending" },
  { value: "ACCEPTED", label: "Accepted" },
  { value: "REVOKED", label: "Revoked" },
] as const;

export function InvitationsPage() {
  const { permissions } = useAuth();
  const notify = useNotify();
  const queryClient = useQueryClient();
  const roles = useRoleOptions(can(permissions, "role.view_all"));
  const [inviting, setInviting] = useState(false);
  const [revoking, setRevoking] = useState<Invitation | null>(null);

  const roleName = (id: string) => roles.data?.items.find((role) => role.id === id)?.name ?? "—";

  const resend = useMutation({
    // Each click is a new intention, so each gets its own key.
    mutationFn: (invitation: Invitation) => resendInvitation(invitation.id, newIdempotencyKey()),
    onSuccess: (invitation) => {
      void queryClient.invalidateQueries({ queryKey: INVITATIONS_KEY });
      notify(
        invitation.email_queued === false
          ? {
              tone: "info",
              title: "New link created",
              description: "The email could not be queued. Try Resend again in a moment.",
            }
          : { title: "Invitation resent", description: "The previous link no longer works." },
      );
    },
    onError: (error) =>
      notify({
        tone: "error",
        title: "Could not resend the invitation",
        description: describeError(error, {
          INVITATION_NOT_PENDING: "Only a pending invitation can be resent.",
        }),
      }),
  });

  const revoke = useMutation({
    mutationFn: (invitation: Invitation) => revokeInvitation(invitation.id),
  });

  async function confirmRevoke() {
    if (!revoking) {
      return;
    }
    try {
      await revoke.mutateAsync(revoking);
      void queryClient.invalidateQueries({ queryKey: INVITATIONS_KEY });
      notify({ title: "Invitation revoked", description: "The link can no longer be used." });
    } catch (error) {
      notify({
        tone: "error",
        title: "Could not revoke the invitation",
        description: describeError(error, {
          INVITATION_NOT_PENDING: "Only a pending invitation can be revoked.",
        }),
      });
      throw error;
    }
  }

  const columns: Array<Column<Invitation>> = [
    { id: "email", header: "Email", sortField: "email", cell: (invitation) => invitation.email },
    { id: "role", header: "Role", cell: (invitation) => roleName(invitation.role_id) },
    {
      id: "status",
      header: "Status",
      sortField: "status",
      cell: (invitation) => <StatusBadge status={invitation.status} />,
    },
    {
      id: "expires",
      header: "Expires",
      sortField: "expires_at",
      cell: (invitation) => formatDateTime(invitation.expires_at),
    },
    {
      id: "sent",
      header: "Last sent",
      cell: (invitation) => (
        <span>
          {formatDateTime(invitation.last_sent_at)}
          {invitation.resend_count > 0 ? (
            <span className="text-xs text-muted-foreground">
              {" "}
              · resent {invitation.resend_count}×
            </span>
          ) : null}
        </span>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Invitations"
        description="Pending, accepted and revoked invitations to platform roles."
        actions={
          <>
            <Link to="/platform-users" className={buttonVariants({ variant: "outline" })}>
              Back to users
            </Link>
            {can(permissions, "invitation.create") ? (
              <Button onClick={() => setInviting(true)}>
                <UserPlus className="size-4" aria-hidden="true" />
                Invite user
              </Button>
            ) : null}
          </>
        }
      />
      <DataTable<Invitation>
        queryKey={INVITATIONS_KEY}
        fetchPage={listInvitations}
        fixedParams={{ scope: "platform" }}
        caption="Platform invitations"
        rowKey={(invitation) => invitation.id}
        columns={columns}
        defaultSort={{ field: "created_at", order: "desc" }}
        search={{ param: "email", label: "Find by email address (exact)" }}
        filters={[{ param: "status", label: "Status", options: STATUS_OPTIONS }]}
        emptyTitle="No invitations"
        emptyDescription="Invite a platform user to see the invitation here."
        rowActions={(invitation) => {
          if (invitation.status !== "PENDING") {
            return [];
          }
          const actions = [];
          if (can(permissions, "invitation.update")) {
            actions.push({ label: "Resend invitation", onSelect: () => resend.mutate(invitation) });
          }
          if (can(permissions, "invitation.delete")) {
            actions.push({
              label: "Revoke invitation",
              destructive: true,
              onSelect: () => setRevoking(invitation),
            });
          }
          return actions;
        }}
      />
      <InviteUserDialog open={inviting} onOpenChange={setInviting} />
      <ConfirmDialog
        open={revoking !== null}
        onOpenChange={(open) => !open && setRevoking(null)}
        title="Revoke this invitation?"
        description={`The link sent to ${revoking?.email ?? "this address"} stops working. You can invite them again later.`}
        confirmLabel="Revoke invitation"
        destructive
        onConfirm={confirmRevoke}
      />
    </div>
  );
}
