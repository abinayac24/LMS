// Institutions' requests to renew, upgrade or downgrade (Phase 5).
// Viewing needs `subscription.view`; approving or rejecting needs `subscription.manage` (the server
// enforces it again). Approving applies the requested plan: a renewal chains from the old expiry, a
// plan change starts a new term from now.
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router";

import {
  approvePlanRequest,
  getPlanRequestImpact,
  getBillingConfig,
  listPlanRequests,
  type PlanRequest,
  type PlanRequestStatus,
  rejectPlanRequest,
  retryApplyPlanRequest,
} from "@/api/platform";
import { useAuth } from "@/auth/AuthProvider";
import { can } from "@/auth/permissions";
import { useNotify } from "@/components/shared/Notifications";
import { PageHeader } from "@/components/shared/PageHeader";
import { describeError, EmptyState, ErrorState, LoadingState } from "@/components/shared/States";
import { Alert } from "@/components/ui/alert";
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
import {
  Badge,
  Card,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
  Textarea,
} from "@/components/ui/primitives";
import { formatDateTime } from "@/lib/format";

const KEY = ["platform", "plan-requests"] as const;

const FILTERS: Array<{ value: PlanRequestStatus | "all"; label: string }> = [
  { value: "pending", label: "Waiting" },
  { value: "awaiting_payment", label: "Awaiting payment" },
  { value: "approved", label: "Approved" },
  { value: "rejected", label: "Rejected" },
  { value: "cancelled", label: "Cancelled" },
  { value: "all", label: "All" },
];

const ERRORS: Record<string, string> = {
  REQUEST_ALREADY_DECIDED: "Someone already decided this request. Reload the list.",
  RENEWAL_STILL_EXPIRED:
    "Renewing from the old expiry would still end in the past. Tick “Renew from now”.",
  SUBSCRIPTION_NOT_ACTIVE: "The institution's plan is suspended or cancelled. Reactivate it first.",
  NO_TERM_TO_RENEW: "This plan has no end date, so there is nothing to renew.",
  PLAN_ARCHIVED: "That plan is archived and cannot be applied.",
};

const TONE: Record<PlanRequestStatus, "warning" | "success" | "danger" | "neutral"> = {
  pending: "warning",
  awaiting_payment: "warning",
  approved: "success",
  rejected: "danger",
  cancelled: "neutral",
};

const LABEL: Record<PlanRequestStatus, string> = {
  pending: "Waiting",
  awaiting_payment: "Awaiting payment",
  approved: "Approved",
  rejected: "Rejected",
  cancelled: "Cancelled",
};

function describeRequest(r: PlanRequest): string {
  return r.kind === "renew"
    ? `Renew ${r.plan_name}`
    : `Change ${r.current_plan_name ?? "plan"} → ${r.plan_name}`;
}

export function PlanRequestsPage() {
  const { permissions } = useAuth();
  const [filter, setFilter] = useState<PlanRequestStatus | "all">("pending");
  const [deciding, setDeciding] = useState<{
    request: PlanRequest;
    action: "approve" | "reject";
  } | null>(null);
  const query = useQuery({
    queryKey: [...KEY, filter],
    queryFn: () => listPlanRequests(filter === "all" ? undefined : filter),
    refetchInterval: 30_000,
  });
  const canManage = can(permissions, "subscription.manage");

  return (
    <div className="space-y-6">
      <PageHeader
        title="Plan requests"
        description="Institutions ask to renew their plan or move to another. Approving applies the plan they chose and tells them by e-mail."
      />
      <div className="flex flex-wrap gap-2" role="tablist" aria-label="Request status">
        {FILTERS.map((f) => (
          <Button
            key={f.value}
            size="sm"
            variant={filter === f.value ? "default" : "outline"}
            onClick={() => setFilter(f.value)}
          >
            {f.label}
          </Button>
        ))}
      </div>
      {query.isPending ? (
        <LoadingState label="Loading requests…" rows={3} />
      ) : query.isError ? (
        <ErrorState error={query.error} onRetry={() => void query.refetch()} />
      ) : query.data.length === 0 ? (
        <EmptyState
          title="No requests"
          description="When an institution asks to renew or change its plan, it appears here."
        />
      ) : (
        <Card>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Institution</TableHead>
                <TableHead>Request</TableHead>
                <TableHead>From</TableHead>
                <TableHead>Sent</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {query.data.map((r) => (
                <TableRow key={r.id}>
                  <TableCell className="font-medium">
                    {r.organization_name ?? r.organization_id.slice(0, 8)}
                  </TableCell>
                  <TableCell>
                    {describeRequest(r)}
                    {r.note ? (
                      <p className="max-w-xs whitespace-pre-wrap text-xs text-muted-foreground">
                        “{r.note}”
                      </p>
                    ) : null}
                  </TableCell>
                  <TableCell>
                    {r.requested_by_name}
                    <p className="text-xs text-muted-foreground">{r.requested_by_email}</p>
                  </TableCell>
                  <TableCell>{formatDateTime(r.requested_at)}</TableCell>
                  <TableCell>
                    <Badge tone={TONE[r.status]}>{LABEL[r.status]}</Badge>
                    {r.source === "self_serve" ? (
                      <p className="text-xs text-muted-foreground">Bought online (no approval)</p>
                    ) : null}
                    {r.invoice_id ? (
                      <p className="text-xs">
                        <Link className="underline" to={`/invoices/${r.invoice_id}`}>
                          Invoice {r.invoice_number}
                        </Link>
                      </p>
                    ) : null}
                    {r.decision_reason ? (
                      <p className="max-w-xs text-xs text-muted-foreground">{r.decision_reason}</p>
                    ) : null}
                  </TableCell>
                  <TableCell className="text-right">
                    {(r.status === "pending" || r.status === "awaiting_payment") && canManage ? (
                      <div className="flex justify-end gap-1">
                        {r.status === "pending" ? (
                          <Button
                            size="sm"
                            onClick={() => setDeciding({ request: r, action: "approve" })}
                          >
                            Approve
                          </Button>
                        ) : null}
                        {r.status === "awaiting_payment" ? <RetryApplyButton request={r} /> : null}
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => setDeciding({ request: r, action: "reject" })}
                        >
                          Reject
                        </Button>
                      </div>
                    ) : null}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </Card>
      )}
      {deciding ? (
        <DecisionDialog
          request={deciding.request}
          action={deciding.action}
          onClose={() => setDeciding(null)}
        />
      ) : null}
    </div>
  );
}

// For a request whose invoice is paid but whose plan was never applied (the apply step failed after
// the payment was saved). The server refuses it while the invoice is unpaid, void or already applied.
function RetryApplyButton({ request }: { request: PlanRequest }) {
  const notify = useNotify();
  const queryClient = useQueryClient();
  const run = useMutation({
    mutationFn: () => retryApplyPlanRequest(request.id),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: KEY });
      void queryClient.invalidateQueries({ queryKey: ["platform", "organization"] });
      notify({ title: "Plan applied", tone: "success" });
    },
    onError: (err) =>
      notify({
        title: "The plan was not applied",
        description: describeError(err, ERRORS) || "Try again in a moment.",
        tone: "error",
      }),
  });
  return (
    <Button
      size="sm"
      variant="outline"
      onClick={() => run.mutate()}
      disabled={run.isPending}
      title="Use when the invoice is paid but the plan did not change"
    >
      {run.isPending ? "Applying…" : "Retry apply"}
    </Button>
  );
}

function DecisionDialog({
  request,
  action,
  onClose,
}: {
  request: PlanRequest;
  action: "approve" | "reject";
  onClose: () => void;
}) {
  const notify = useNotify();
  const queryClient = useQueryClient();
  const [reason, setReason] = useState("");
  const [fromNow, setFromNow] = useState(false);
  const holdDefault = useQuery({
    queryKey: ["platform", "billing-config"],
    queryFn: getBillingConfig,
  });
  const [hold, setHold] = useState<boolean | null>(null);
  const impact = useQuery({
    queryKey: ["platform", "plan-request-impact", request.id],
    queryFn: () => getPlanRequestImpact(request.id),
    enabled: action === "approve" && request.kind === "change",
  });
  // A free plan is never held (no invoice exists to wait for), so the choice is not offered.
  const isFree = request.plan_price_minor === 0;
  const holdUntilPaid = !isFree && (hold ?? holdDefault.data?.hold_default ?? false);
  const [error, setError] = useState<string | null>(null);

  const run = useMutation({
    mutationFn: () =>
      action === "approve"
        ? approvePlanRequest(request.id, {
            from_now: fromNow,
            hold_until_paid: holdUntilPaid,
            reason: reason.trim() || undefined,
          })
        : rejectPlanRequest(request.id, reason.trim()),
  });

  async function submit() {
    setError(null);
    if (action === "reject" && reason.trim().length < 3) {
      setError("Give the institution a short reason (3 characters or more).");
      return;
    }
    try {
      const result = await run.mutateAsync();
      void queryClient.invalidateQueries({ queryKey: KEY });
      void queryClient.invalidateQueries({ queryKey: ["platform", "organization"] });
      notify({
        title:
          action === "approve"
            ? holdUntilPaid
              ? "Approved, waiting for payment"
              : "Plan applied"
            : "Request rejected",
        description:
          result.email_sent === false
            ? "Done, but the e-mail to the institution could not be sent. Check Notification Management."
            : "The institution has been told by e-mail.",
      });
      onClose();
    } catch (err) {
      const code = (err as { code?: string }).code ?? "";
      setError(describeError(err, ERRORS) || ERRORS[code] || "Could not save that.");
    }
  }

  return (
    <Dialog open onOpenChange={(open) => (!open ? onClose() : undefined)}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{action === "approve" ? "Approve request" : "Reject request"}</DialogTitle>
          <DialogDescription>
            {describeRequest(request)} for {request.organization_name ?? "this institution"}.
            {action === "approve"
              ? request.kind === "renew"
                ? " One more term is added, starting from the old expiry."
                : " The institution moves to the new plan and a new term starts now."
              : " The institution sees your reason."}
          </DialogDescription>
        </DialogHeader>
        {action === "approve" && request.kind === "renew" ? (
          <label className="flex items-start gap-2 text-sm">
            <input
              type="checkbox"
              className="mt-1"
              checked={fromNow}
              onChange={(e) => setFromNow(e.target.checked)}
            />
            <span>Renew from now instead of from the old expiry</span>
          </label>
        ) : null}
        {action === "approve" && impact.data?.shortfalls.length ? (
          <Alert variant="info" role="alert">
            The institution already uses more than this plan allows:{" "}
            {impact.data.shortfalls.map((f) => `${f.label} ${f.used} of ${f.allowed}`).join(", ")}.
            Their data stays, but they could not add more. You can still approve.
          </Alert>
        ) : null}
        {action === "approve" && impact.data && !impact.data.available ? (
          <p className="text-sm text-muted-foreground">
            Their current usage could not be checked against the new plan right now.
          </p>
        ) : null}
        {action === "approve" && isFree ? (
          <p className="text-sm text-muted-foreground">
            This plan is free, so it starts now and no invoice is raised.
          </p>
        ) : null}
        {action === "approve" && !isFree ? (
          <label className="flex items-start gap-2 text-sm">
            <input
              type="checkbox"
              className="mt-1"
              checked={holdUntilPaid}
              onChange={(e) => setHold(e.target.checked)}
            />
            <span>
              Apply the plan only after the invoice is paid. Unticked, the plan starts now and the
              invoice is due in a few days.
            </span>
          </label>
        ) : null}
        <div className="space-y-1.5">
          <Label htmlFor="decision-reason">
            {action === "approve" ? "Note (optional)" : "Reason"}
          </Label>
          <Textarea
            id="decision-reason"
            value={reason}
            maxLength={500}
            onChange={(e) => setReason(e.target.value)}
          />
        </div>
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
            variant={action === "reject" ? "destructive" : "default"}
            onClick={() => void submit()}
            disabled={run.isPending}
          >
            {run.isPending ? "Saving…" : action === "approve" ? "Approve and apply" : "Reject"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
