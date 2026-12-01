import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft } from "lucide-react";
import { useState } from "react";
import { Link, useParams } from "react-router";

import {
  getUser,
  reactivateUser,
  suspendUser,
  SUSPEND_REASONS,
  type SuspendReason,
} from "@/api/platform";
import { useAuth, useCurrentUser } from "@/auth/AuthProvider";
import { can } from "@/auth/permissions";
import { ConfirmDialog } from "@/components/shared/ConfirmDialog";
import { useNotify } from "@/components/shared/Notifications";
import { PageHeader } from "@/components/shared/PageHeader";
import { describeError, ErrorState, LoadingState } from "@/components/shared/States";
import { StatusBadge } from "@/components/shared/StatusBadge";
import { Button } from "@/components/ui/button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { formatDateTime } from "@/lib/format";
import { RolesPanel } from "@/modules/platform-users/RolesPanel";
import { SessionsPanel } from "@/modules/platform-users/SessionsPanel";
import { USER_KEY, USERS_KEY } from "@/modules/platform-users/queries";

export function UserDetailPage() {
  const { userId = "" } = useParams();
  const me = useCurrentUser();
  const { permissions } = useAuth();
  const notify = useNotify();
  const queryClient = useQueryClient();
  const [confirming, setConfirming] = useState(false);

  const query = useQuery({
    queryKey: [...USER_KEY, userId],
    queryFn: () => getUser(userId),
    enabled: Boolean(userId),
  });
  const change = useMutation({
    mutationFn: ({ suspend, reason }: { suspend: boolean; reason: SuspendReason }) =>
      (suspend ? suspendUser : reactivateUser)(userId, reason),
  });

  if (query.isPending) {
    return <LoadingState label="Loading the account…" rows={4} />;
  }
  if (query.isError) {
    return <ErrorState error={query.error} onRetry={() => void query.refetch()} />;
  }
  const user = query.data;
  const isSelf = user.id === me.user_id;
  const canChangeStatus =
    can(permissions, "user.update") &&
    !isSelf &&
    (user.status === "ACTIVE" || user.status === "SUSPENDED");
  const suspending = user.status === "ACTIVE";

  async function confirm(reason: string | null) {
    if (!reason) {
      return;
    }
    try {
      await change.mutateAsync({ suspend: suspending, reason: reason as SuspendReason });
      void queryClient.invalidateQueries({ queryKey: USER_KEY });
      void queryClient.invalidateQueries({ queryKey: USERS_KEY });
      notify({
        title: suspending ? "Account suspended" : "Account reactivated",
        description: suspending
          ? "Their sessions were ended and they lose access on their next request."
          : "They can sign in again.",
      });
    } catch (error) {
      notify({
        tone: "error",
        title: suspending ? "Could not suspend the account" : "Could not reactivate the account",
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
      <Link
        to="/platform-users"
        className="inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="size-4" aria-hidden="true" />
        All platform users
      </Link>
      <PageHeader
        title={user.full_name}
        description={`${user.email} · Created ${formatDateTime(user.created_at)}`}
        actions={
          <>
            <StatusBadge status={user.status} />
            {canChangeStatus ? (
              <Button
                variant={suspending ? "destructive" : "default"}
                onClick={() => setConfirming(true)}
              >
                {suspending ? "Suspend account" : "Reactivate account"}
              </Button>
            ) : null}
          </>
        }
      />
      <Tabs defaultValue="roles">
        <TabsList aria-label="Account sections">
          <TabsTrigger value="roles">Roles and permissions</TabsTrigger>
          {can(permissions, "session.view_all") ? (
            <TabsTrigger value="sessions">Sessions</TabsTrigger>
          ) : null}
        </TabsList>
        <TabsContent value="roles">
          <RolesPanel user={user} />
        </TabsContent>
        {can(permissions, "session.view_all") ? (
          <TabsContent value="sessions">
            <SessionsPanel userId={user.id} userName={user.full_name} />
          </TabsContent>
        ) : null}
      </Tabs>
      <ConfirmDialog
        open={confirming}
        onOpenChange={setConfirming}
        title={suspending ? "Suspend this account?" : "Reactivate this account?"}
        description={
          suspending
            ? `${user.full_name} will be signed out everywhere and lose access on their next request.`
            : `${user.full_name} will be able to sign in again.`
        }
        confirmLabel={suspending ? "Suspend account" : "Reactivate account"}
        destructive={suspending}
        reasons={SUSPEND_REASONS}
        onConfirm={confirm}
      />
    </div>
  );
}
