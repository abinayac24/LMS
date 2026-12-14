// Every organization administrator's invitation in one place: who was invited, when, whether it was
// accepted, has expired or is still open. Resend issues a fresh link (the old one stops working);
// Revoke ends an open invitation at once. Needs `organization.view_all`; the actions need
// `organization.update`. The server enforces both again, and never sends the link itself here.
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useMemo, useState } from "react";

import {
  listAdminInvitations,
  resendAdminInvitation,
  revokeAdminInvitation,
  type AdminInvitationItem,
  type AdminInvitationState,
} from "@/api/platform";
import { useAuth } from "@/auth/AuthProvider";
import { can } from "@/auth/permissions";
import { ConfirmDialog } from "@/components/shared/ConfirmDialog";
import { useNotify } from "@/components/shared/Notifications";
import { EmptyState, ErrorState, LoadingState, describeError } from "@/components/shared/States";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import {
  Badge,
  NativeSelect,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/primitives";
import { formatDateTime } from "@/lib/format";

export const INVITATIONS_KEY = ["platform", "invitations"] as const;

const STATE_LABEL: Record<AdminInvitationState, string> = {
  pending: "Pending",
  expired: "Expired",
  accepted: "Accepted",
  suspended: "Suspended",
};
const STATE_TONE: Record<AdminInvitationState, "info" | "warning" | "success" | "neutral"> = {
  pending: "info",
  expired: "warning",
  accepted: "success",
  suspended: "neutral",
};

const ERRORS: Record<string, string> = {
  ALREADY_ACTIVATED: "This administrator has already accepted the invitation.",
  NO_OPEN_INVITATION: "There is no open invitation to revoke. Refresh the list.",
  NOT_FOUND: "This administrator no longer exists.",
};

export function InvitationsDialog({
  open,
  onOpenChange,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const { permissions } = useAuth();
  const canAct = can(permissions, "organization.update");
  const notify = useNotify();
  const queryClient = useQueryClient();
  const [search, setSearch] = useState("");
  const [state, setState] = useState<"" | AdminInvitationState>("");
  const [revoking, setRevoking] = useState<AdminInvitationItem | null>(null);

  const query = useQuery({
    queryKey: INVITATIONS_KEY,
    queryFn: listAdminInvitations,
    enabled: open,
  });

  const rows = useMemo(() => {
    const needle = search.trim().toLowerCase();
    return (query.data ?? []).filter(
      (row) =>
        (state === "" || row.state === state) &&
        (needle === "" ||
          [row.organization_name, row.organization_code ?? "", row.full_name, row.email].some((v) =>
            v.toLowerCase().includes(needle),
          )),
    );
  }, [query.data, search, state]);

  const resend = useMutation({
    mutationFn: (row: AdminInvitationItem) => resendAdminInvitation(row.organization_id),
    onSuccess: (result) => {
      notify({
        title: result.email_sent ? "Invitation sent" : "Invitation created, e-mail not sent",
        description: result.email_sent
          ? `A new link was e-mailed to ${result.email}. The previous link no longer works.`
          : "A new link was created but the e-mail could not be delivered. Check Notification Management and resend.",
        tone: result.email_sent ? "success" : "error",
      });
      void queryClient.invalidateQueries({ queryKey: INVITATIONS_KEY });
    },
    onError: (error) =>
      notify({
        title: "The invitation was not sent",
        description: describeError(error, ERRORS),
        tone: "error",
      }),
  });

  const revoke = useMutation({
    mutationFn: (row: AdminInvitationItem) =>
      revokeAdminInvitation(row.organization_id, row.user_id),
    onSuccess: () => {
      notify({
        title: "Invitation revoked",
        description: "The link no longer works. You can send a new invitation at any time.",
        tone: "success",
      });
      void queryClient.invalidateQueries({ queryKey: INVITATIONS_KEY });
    },
    onError: (error) =>
      notify({
        title: "The invitation was not revoked",
        description: describeError(error, ERRORS),
        tone: "error",
      }),
  });

  return (
    <>
      <Dialog open={open} onOpenChange={onOpenChange}>
        <DialogContent className="max-w-5xl">
          <DialogHeader>
            <DialogTitle>Invitations</DialogTitle>
            <DialogDescription>
              Administrator invitations for every organization. Resend sends a fresh link and ends
              the old one; Revoke ends an open invitation now.
            </DialogDescription>
          </DialogHeader>
          <div className="flex flex-wrap gap-3">
            <Input
              aria-label="Search invitations"
              placeholder="Search organization, name or e-mail"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              className="min-w-64 flex-1"
            />
            <NativeSelect
              aria-label="Filter by status"
              value={state}
              onChange={(event) => setState(event.target.value as "" | AdminInvitationState)}
              className="w-44"
            >
              <option value="">All statuses</option>
              {(Object.keys(STATE_LABEL) as AdminInvitationState[]).map((key) => (
                <option key={key} value={key}>
                  {STATE_LABEL[key]}
                </option>
              ))}
            </NativeSelect>
          </div>
          <div className="max-h-[55vh] overflow-auto">
            {query.isPending ? (
              <LoadingState label="Loading invitations" />
            ) : query.isError ? (
              <ErrorState error={query.error} onRetry={() => void query.refetch()} />
            ) : rows.length === 0 ? (
              <EmptyState
                title="No invitations"
                description={
                  (query.data ?? []).length === 0
                    ? "An invitation is created when an organization is created."
                    : "No invitation matches the search or filter."
                }
              />
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Organization</TableHead>
                    <TableHead>Administrator</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Sent</TableHead>
                    <TableHead>Expires</TableHead>
                    <TableHead>
                      <span className="sr-only">Actions</span>
                    </TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {rows.map((row) => (
                    <TableRow key={`${row.organization_id}-${row.user_id}`}>
                      <TableCell>
                        <p className="font-medium">{row.organization_name}</p>
                        {row.organization_code ? (
                          <p className="font-mono text-xs text-muted-foreground">
                            {row.organization_code}
                          </p>
                        ) : null}
                      </TableCell>
                      <TableCell>
                        <p>{row.full_name}</p>
                        <p className="text-xs text-muted-foreground">{row.email}</p>
                      </TableCell>
                      <TableCell>
                        <Badge tone={STATE_TONE[row.state]}>{STATE_LABEL[row.state]}</Badge>
                      </TableCell>
                      <TableCell className="text-sm">{formatDateTime(row.sent_at)}</TableCell>
                      <TableCell className="text-sm">
                        {row.state === "accepted"
                          ? `Accepted ${formatDateTime(row.accepted_at)}`
                          : formatDateTime(row.expires_at)}
                      </TableCell>
                      <TableCell>
                        {canAct && (row.state === "pending" || row.state === "expired") ? (
                          <div className="flex justify-end gap-2">
                            <Button
                              variant="outline"
                              size="sm"
                              disabled={resend.isPending}
                              onClick={() => resend.mutate(row)}
                            >
                              Resend
                            </Button>
                            {row.state === "pending" ? (
                              <Button variant="outline" size="sm" onClick={() => setRevoking(row)}>
                                Revoke
                              </Button>
                            ) : null}
                          </div>
                        ) : null}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
          </div>
        </DialogContent>
      </Dialog>
      <ConfirmDialog
        open={revoking !== null}
        onOpenChange={(next) => !next && setRevoking(null)}
        title="Revoke this invitation?"
        description={
          revoking
            ? `The link sent to ${revoking.email} stops working immediately. ${revoking.organization_name} keeps its account and you can resend an invitation later.`
            : ""
        }
        confirmLabel="Revoke invitation"
        destructive
        onConfirm={async () => {
          if (revoking) {
            await revoke.mutateAsync(revoking);
          }
          setRevoking(null);
        }}
      />
    </>
  );
}
