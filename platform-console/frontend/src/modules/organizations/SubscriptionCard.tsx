// The "Plan" card of an institution (Super Admin console): plan, term, a live countdown, the
// lifecycle state (active / grace / restricted) and the actions that change it. Reading needs
// `subscription.view`, every action `subscription.manage` (the server enforces both).
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { Link } from "react-router";

import {
  changeSubscriptionStatus,
  extendSubscription,
  getSubscription,
  renewSubscription,
  setSubscriptionEnforcement,
  setSubscriptionGrace,
  type LifecycleState,
  type SubscriptionDetail,
} from "@/api/platform";
import { ApiError } from "@/api/client";
import { useAuth } from "@/auth/AuthProvider";
import { can } from "@/auth/permissions";
import { useNotify } from "@/components/shared/Notifications";
import { describeError, ErrorState, LoadingState } from "@/components/shared/States";
import {
  DurationField,
  durationToSeconds,
  type DurationValue,
} from "@/components/shared/DurationField";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Label } from "@/components/ui/label";
import { Badge, Card, Textarea } from "@/components/ui/primitives";
import { formatCountdown, formatDuration, lifecycleAt } from "@/lib/duration";
import { formatDateTime } from "@/lib/format";
import { ORGANIZATION_KEY } from "@/modules/organizations/queries";

const SUBSCRIPTION_KEY = ["platform", "subscription"] as const;

const STATE_LABEL: Record<LifecycleState, string> = {
  active: "Active",
  grace: "In grace period",
  restricted: "Restricted",
};
const STATE_TONE: Record<LifecycleState, "success" | "warning" | "danger"> = {
  active: "success",
  grace: "warning",
  restricted: "danger",
};

const ERRORS: Record<string, string> = {
  SUBSCRIPTION_NOT_FOUND: "This institution has no plan yet.",
  SUBSCRIPTION_NOT_ACTIVE: "Reactivate the subscription first.",
  NO_TERM_TO_RENEW: "This plan has no end date, so there is nothing to renew.",
  NO_TERM_TO_EXTEND: "This plan has no end date to extend.",
  RENEWAL_STILL_EXPIRED:
    "Renewing from the old expiry would still end in the past. Use “Renew from now” or extend the term.",
  INVALID_TRANSITION: "That change is not possible in the current state.",
  INVALID_GRACE: "Grace must be between 0 seconds and 10 years.",
  INVALID_EXTENSION: "The extension must be between 1 second and 10 years.",
};

export function LifecycleBadge({ state }: { state: LifecycleState | null | undefined }) {
  if (!state) return null;
  return <Badge tone={STATE_TONE[state]}>{STATE_LABEL[state]}</Badge>;
}

type Action =
  | "renew"
  | "extend"
  | "grace"
  | "suspend"
  | "cancel"
  | "reactivate"
  | "enforce"
  | "report_only"
  | null;

export function SubscriptionCard({ orgId }: { orgId: string }) {
  const { permissions } = useAuth();
  const canView = can(permissions, "subscription.view");
  const canManage = can(permissions, "subscription.manage");
  const query = useQuery({
    queryKey: [...SUBSCRIPTION_KEY, orgId],
    queryFn: () => getSubscription(orgId),
    enabled: canView,
    refetchInterval: 30_000,
    retry: false,
  });
  const [action, setAction] = useState<Action>(null);

  // The server's clock, ticking every second: the countdown and the badge follow it, not this
  // computer's clock.
  const [nowMs, setNowMs] = useState(() => Date.now());
  const [offset, setOffset] = useState(0);
  const serverTime = query.data?.server_time;
  useEffect(() => {
    if (serverTime) setOffset(new Date(serverTime).getTime() - Date.now());
  }, [serverTime, query.dataUpdatedAt]);
  useEffect(() => {
    const timer = window.setInterval(() => setNowMs(Date.now()), 1000);
    return () => window.clearInterval(timer);
  }, []);

  if (!canView) {
    return null;
  }
  if (query.isLoading) {
    return (
      <Card className="p-6">
        <LoadingState label="Loading plan" />
      </Card>
    );
  }
  const noPlan = query.error instanceof ApiError && query.error.code === "SUBSCRIPTION_NOT_FOUND";
  if (noPlan) {
    return (
      <Card className="p-6 space-y-2">
        <h2 className="text-base font-semibold text-foreground">Plan</h2>
        <p className="text-sm text-muted-foreground">
          No plan is assigned, so this institution has no feature or usage restrictions. Choose a
          plan under Edit organization.
        </p>
      </Card>
    );
  }
  if (query.error || !query.data) {
    return (
      <Card className="p-6">
        <ErrorState error={query.error} onRetry={() => void query.refetch()} />
      </Card>
    );
  }

  const sub = query.data;
  const now = nowMs + offset;
  const live = lifecycleAt(sub.status, sub.term_end, sub.grace_ends_at, now);
  const hasEnd = sub.term_end !== null;
  const endMs = hasEnd ? new Date(sub.term_end as string).getTime() : 0;
  const graceMs = sub.grace_ends_at ? new Date(sub.grace_ends_at).getTime() : 0;
  const inactive = sub.status !== "active";

  let countdown: string;
  if (inactive) {
    countdown = sub.status === "suspended" ? "Suspended" : "Cancelled";
  } else if (!hasEnd) {
    countdown = "No end date";
  } else if (now < endMs) {
    countdown = `Ends in ${formatCountdown(endMs - now)}`;
  } else if (now < graceMs) {
    countdown = `Grace ends in ${formatCountdown(graceMs - now)}`;
  } else {
    countdown = "Term and grace have ended";
  }

  return (
    <Card className="p-6 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-3">
          <h2 className="text-base font-semibold text-foreground">Plan</h2>
          <LifecycleBadge state={live} />
          {inactive ? <Badge tone="neutral">{sub.status}</Badge> : null}
          <Badge tone={sub.enforcement_mode === "enforce" ? "info" : "neutral"}>
            {sub.enforcement_mode === "enforce" ? "Enforcing" : "Report only"}
          </Badge>
        </div>
        <p className="text-sm font-medium text-foreground" aria-live="off">
          {countdown}
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-4">
        <Info label="Plan" value={sub.plan_name} />
        <Info label="Term started" value={formatDateTime(sub.term_start)} />
        <Info
          label="Term ends"
          value={sub.term_end ? formatDateTime(sub.term_end) : formatDuration(null)}
        />
        <Info
          label="Grace period"
          value={`${formatDuration(sub.effective_grace_seconds)}${sub.grace_seconds === null ? " (platform default)" : " (this institution)"}`}
        />
      </div>
      {sub.grace_ends_at && !inactive ? (
        <p className="text-xs text-muted-foreground">
          Grace ends {formatDateTime(sub.grace_ends_at)}. After that the plan decides what is
          read-only or hidden.
        </p>
      ) : null}

      {canManage ? (
        <div className="flex flex-wrap gap-2">
          {sub.status === "active" ? (
            <>
              <Button size="sm" onClick={() => setAction("renew")} disabled={!hasEnd}>
                Renew
              </Button>
              <Button
                size="sm"
                variant="outline"
                onClick={() => setAction("extend")}
                disabled={!hasEnd}
              >
                Extend
              </Button>
              <Button size="sm" variant="outline" onClick={() => setAction("grace")}>
                Set grace
              </Button>
              <Button size="sm" variant="outline" onClick={() => setAction("suspend")}>
                Suspend
              </Button>
            </>
          ) : (
            <Button size="sm" onClick={() => setAction("reactivate")}>
              Reactivate
            </Button>
          )}
          {sub.licensed ? (
            <Link
              to={`/licenses/${orgId}`}
              className="inline-flex h-8 items-center rounded-md border border-border px-3 text-sm hover:bg-muted"
            >
              Licensed: always enforced. Open license
            </Link>
          ) : (
            <Button
              size="sm"
              variant="outline"
              onClick={() =>
                setAction(sub.enforcement_mode === "enforce" ? "report_only" : "enforce")
              }
            >
              {sub.enforcement_mode === "enforce" ? "Turn enforcement off" : "Turn enforcement on"}
            </Button>
          )}
          {sub.status !== "cancelled" ? (
            <Button size="sm" variant="destructive" onClick={() => setAction("cancel")}>
              Cancel subscription
            </Button>
          ) : null}
        </div>
      ) : null}

      {sub.history.length > 0 ? (
        <details className="text-sm">
          <summary className="cursor-pointer text-muted-foreground">Term history</summary>
          <ul className="mt-2 space-y-1">
            {sub.history.map((h, i) => (
              <li key={`${h.created_at}-${i}`} className="text-xs text-muted-foreground">
                <span className="font-medium text-foreground">{h.source.replace("_", " ")}</span> ·{" "}
                {h.plan_code} · {formatDateTime(h.term_start)} →{" "}
                {h.term_end ? formatDateTime(h.term_end) : "no end date"}
                {h.reason ? ` · ${h.reason}` : ""}
              </li>
            ))}
          </ul>
        </details>
      ) : null}

      <ActionDialog orgId={orgId} sub={sub} action={action} onClose={() => setAction(null)} />
    </Card>
  );
}

function Info({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <Label className="text-muted-foreground">{label}</Label>
      <p className="text-sm font-medium text-foreground">{value}</p>
    </div>
  );
}

const TITLES: Record<NonNullable<Action>, string> = {
  renew: "Renew the plan",
  extend: "Extend the term",
  grace: "Set the grace period",
  suspend: "Suspend the subscription",
  cancel: "Cancel the subscription",
  reactivate: "Reactivate the subscription",
  enforce: "Turn enforcement on",
  report_only: "Turn enforcement off",
};

function ActionDialog({
  orgId,
  sub,
  action,
  onClose,
}: {
  orgId: string;
  sub: SubscriptionDetail;
  action: Action;
  onClose: () => void;
}) {
  const queryClient = useQueryClient();
  const notify = useNotify();
  const [reason, setReason] = useState("");
  const [fromNow, setFromNow] = useState(false);
  const [duration, setDuration] = useState<DurationValue>({ amount: "1", unit: "days" });
  const [useDefault, setUseDefault] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [needsFromNow, setNeedsFromNow] = useState(false);

  useEffect(() => {
    if (action) {
      setReason("");
      setFromNow(false);
      setNeedsFromNow(false);
      setError(null);
      setUseDefault(sub.grace_seconds === null);
      setDuration({ amount: "1", unit: "days" });
    }
  }, [action, sub.grace_seconds]);

  const run = useMutation({
    mutationFn: async (kind: NonNullable<Action>) => {
      const trimmed = reason.trim();
      switch (kind) {
        case "renew":
          return renewSubscription(orgId, {
            from_now: fromNow,
            ...(trimmed ? { reason: trimmed } : {}),
          });
        case "extend": {
          const seconds = durationToSeconds(duration, 1);
          if (seconds === null) throw new Error("INVALID_EXTENSION");
          return extendSubscription(orgId, { seconds, reason: trimmed });
        }
        case "grace": {
          if (useDefault) return setSubscriptionGrace(orgId, null);
          const seconds = durationToSeconds(duration, 0);
          if (seconds === null) throw new Error("INVALID_GRACE");
          return setSubscriptionGrace(orgId, seconds);
        }
        case "enforce":
          return setSubscriptionEnforcement(orgId, "enforce");
        case "report_only":
          return setSubscriptionEnforcement(orgId, "report_only");
        default:
          return changeSubscriptionStatus(orgId, kind, trimmed);
      }
    },
  });

  if (!action) return null;
  const noReason = action === "grace" || action === "enforce" || action === "report_only";
  const needsReason =
    action === "extend" || action === "suspend" || action === "cancel" || action === "reactivate";

  async function submit() {
    if (!action) return;
    if (needsReason && reason.trim().length < 5) {
      setError("Give a reason of at least 5 characters.");
      return;
    }
    setError(null);
    try {
      const result = await run.mutateAsync(action);
      void queryClient.invalidateQueries({ queryKey: SUBSCRIPTION_KEY });
      void queryClient.invalidateQueries({ queryKey: ORGANIZATION_KEY });
      notify({
        title: TITLES[action],
        description:
          result.entitlements_pushed === false
            ? "Saved, but the institution service did not receive it yet. Use Apply on the Plans page."
            : "Saved.",
      });
      onClose();
    } catch (err) {
      const code = err instanceof Error && !("code" in err) ? err.message : "";
      if ((err as { code?: string }).code === "RENEWAL_STILL_EXPIRED") setNeedsFromNow(true);
      setError(describeError(err, ERRORS) || ERRORS[code] || "Could not save that.");
    }
  }

  return (
    <Dialog open onOpenChange={(open) => (!open ? onClose() : undefined)}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{TITLES[action]}</DialogTitle>
          <DialogDescription>{describeAction(action, sub)}</DialogDescription>
        </DialogHeader>

        {action === "renew" ? (
          <label className="flex items-start gap-2 text-sm">
            <input
              type="checkbox"
              className="mt-1"
              checked={fromNow}
              onChange={(e) => setFromNow(e.target.checked)}
            />
            <span>
              Renew from now instead of from the old expiry
              {needsFromNow ? (
                <span className="block text-xs text-danger">
                  The old expiry is too far in the past: tick this to restart the term now.
                </span>
              ) : null}
            </span>
          </label>
        ) : null}

        {action === "extend" || (action === "grace" && !useDefault) ? (
          <div className="space-y-1.5">
            <Label htmlFor="sub-duration">
              {action === "extend" ? "Extend the term by" : "Grace period"}
            </Label>
            <DurationField
              id="sub-duration"
              label={action === "extend" ? "Extension" : "Grace"}
              value={duration}
              onChange={setDuration}
            />
          </div>
        ) : null}
        {action === "grace" ? (
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={useDefault}
              onChange={(e) => setUseDefault(e.target.checked)}
            />
            Use the platform default ({formatDuration(sub.default_grace_seconds)})
          </label>
        ) : null}

        {noReason ? null : (
          <div className="space-y-1.5">
            <Label htmlFor="sub-reason">Reason{needsReason ? "" : " (optional)"}</Label>
            <Textarea
              id="sub-reason"
              value={reason}
              maxLength={500}
              onChange={(e) => setReason(e.target.value)}
            />
          </div>
        )}

        {error ? (
          <p role="alert" className="text-sm text-danger">
            {error}
          </p>
        ) : null}
        <DialogFooter>
          <Button variant="outline" onClick={onClose} disabled={run.isPending}>
            Close
          </Button>
          <Button
            variant={action === "cancel" || action === "suspend" ? "destructive" : "default"}
            onClick={() => void submit()}
            disabled={run.isPending}
          >
            {run.isPending ? "Saving…" : TITLES[action]}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

function describeAction(action: NonNullable<Action>, sub: SubscriptionDetail): string {
  switch (action) {
    case "renew":
      return `Adds one ${sub.plan_term_seconds ? formatDuration(sub.plan_term_seconds) : "plan"} term, counted from the current end (${sub.term_end ? formatDateTime(sub.term_end) : "none"}), so there is no gap and no overlap.`;
    case "extend":
      return "Moves the end of the current term later by an exact amount of time.";
    case "grace":
      return "How long the institution keeps working normally after its term ends, before restrictions begin. Zero means restrictions start at the exact end.";
    case "suspend":
      return "Treated like a finished grace period: the plan's restrictions apply until you reactivate it.";
    case "cancel":
      return "Treated like a finished grace period. You can reactivate it later.";
    case "reactivate":
      return "Makes the subscription active again. If its term has already ended, renew it too.";
    case "enforce":
      return "The institution's plan is applied for real: features its plan does not include, and read-only or hidden features after the grace period, are refused, and new items beyond the plan's limits are refused. Sign-in always keeps working.";
    case "report_only":
      return "The plan is only recorded, never applied: nothing is refused.";
  }
}
