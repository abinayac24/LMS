import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import {
  listUserSessions,
  revokeAllUserSessions,
  revokeUserSession,
  type PlatformSession,
} from "@/api/platform";
import { useAuth, useCurrentUser } from "@/auth/AuthProvider";
import { can } from "@/auth/permissions";
import { ConfirmDialog } from "@/components/shared/ConfirmDialog";
import { DataTable, type Column } from "@/components/shared/DataTable";
import { useNotify } from "@/components/shared/Notifications";
import { describeError } from "@/components/shared/States";
import { StatusBadge } from "@/components/shared/StatusBadge";
import { Button } from "@/components/ui/button";
import { formatDateTime } from "@/lib/format";
import { SESSIONS_KEY } from "@/modules/platform-users/queries";

const STATUS_OPTIONS = [
  { value: "active", label: "Active" },
  { value: "ended", label: "Ended" },
] as const;

const ERRORS = {
  ESCALATION_DENIED:
    "You cannot end the sessions of an account that holds more permissions than you.",
  CANNOT_CHANGE_OWN_ACCOUNT: "Use your own sessions page to end your sessions.",
  SESSION_NOT_FOUND: "That session has already ended.",
} as const;

export function SessionsPanel({ userId, userName }: { userId: string; userName: string }) {
  const me = useCurrentUser();
  const { permissions } = useAuth();
  const notify = useNotify();
  const queryClient = useQueryClient();
  const [target, setTarget] = useState<PlatformSession | "all" | null>(null);

  const isSelf = userId === me.user_id;
  const canEnd = can(permissions, "session.delete_all") && !isSelf;

  const endOne = useMutation({
    mutationFn: (session: PlatformSession) => revokeUserSession(userId, session.id),
  });
  const endAll = useMutation({ mutationFn: () => revokeAllUserSessions(userId) });

  async function confirm() {
    if (!target) {
      return;
    }
    try {
      const result =
        target === "all" ? await endAll.mutateAsync() : await endOne.mutateAsync(target);
      void queryClient.invalidateQueries({ queryKey: SESSIONS_KEY });
      notify({
        title: target === "all" ? "Sessions ended" : "Session ended",
        description:
          target === "all"
            ? `${result.revoked} active ${result.revoked === 1 ? "session was" : "sessions were"} ended.`
            : `${userName} must sign in again on that device.`,
      });
    } catch (error) {
      notify({
        tone: "error",
        title: "Could not end the session",
        description: describeError(error, ERRORS),
      });
      throw error;
    }
  }

  const columns: Array<Column<PlatformSession>> = [
    { id: "device", header: "Device", cell: (session) => session.device ?? "Unknown device" },
    {
      id: "started",
      header: "Signed in",
      sortField: "created_at",
      cell: (s) => formatDateTime(s.created_at),
    },
    {
      id: "used",
      header: "Last used",
      sortField: "last_used_at",
      cell: (s) => formatDateTime(s.last_used_at),
    },
    { id: "expires", header: "Expires", cell: (s) => formatDateTime(s.expires_at) },
    {
      id: "status",
      header: "Status",
      cell: (session) =>
        session.active ? (
          <StatusBadge status="ACTIVE" />
        ) : (
          <StatusBadge status="ENDED" label="Ended" />
        ),
    },
  ];

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-sm text-muted-foreground">
          Sessions show the browser and system only. Network addresses are never shown.
        </p>
        {canEnd ? (
          <Button variant="outline" size="sm" onClick={() => setTarget("all")}>
            End all sessions
          </Button>
        ) : null}
      </div>
      {isSelf ? (
        <p className="text-sm text-muted-foreground">
          These are your own sessions. End them from your own account, not from this list.
        </p>
      ) : null}
      <DataTable<PlatformSession>
        queryKey={[...SESSIONS_KEY, userId]}
        fetchPage={(params) => listUserSessions(userId, params)}
        caption={`Sessions of ${userName}`}
        rowKey={(session) => session.id}
        columns={columns}
        defaultSort={{ field: "created_at", order: "desc" }}
        filters={[{ param: "status", label: "Status", options: STATUS_OPTIONS }]}
        emptyTitle="No sessions"
        emptyDescription="This account has not signed in yet, or no session matches the filter."
        rowActions={(session) =>
          canEnd && session.active
            ? [{ label: "End session", destructive: true, onSelect: () => setTarget(session) }]
            : []
        }
      />
      <ConfirmDialog
        open={target !== null}
        onOpenChange={(open) => !open && setTarget(null)}
        title={target === "all" ? "End all sessions?" : "End this session?"}
        description={
          target === "all"
            ? `${userName} will be signed out everywhere and must sign in again.`
            : `${userName} will be signed out on that device.`
        }
        confirmLabel={target === "all" ? "End all sessions" : "End session"}
        destructive
        onConfirm={confirm}
      />
    </div>
  );
}
