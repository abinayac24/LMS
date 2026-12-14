// Reconciliation (Phase 8b-5): our online payments against Razorpay's own list. Read only: it shows where
// the two disagree so finance can act (the invoice screen is where a payment is reversed).
// Viewing needs `subscription.view`. No card data is ever shown, only ids, amounts and statuses.
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import {
  cancelOnlinePayment,
  checkOnlinePayment,
  clearPaymentHold,
  getOnlinePaymentTimeline,
  getOnlinePayments,
  getPaymentHolds,
  getReconciliation,
  type ReconciliationItem,
} from "@/api/platform";
import { useAuth } from "@/auth/AuthProvider";
import { can } from "@/auth/permissions";
import { PageHeader } from "@/components/shared/PageHeader";
import { EmptyState, ErrorState, LoadingState } from "@/components/shared/States";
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
import { formatPrice } from "@/modules/plans/queries";

const PERIODS = [7, 30, 90] as const;

const LABEL: Record<string, string> = {
  not_applied: "Money received, not recorded",
  amount_differs: "Amount differs",
  refund_not_reversed: "Refunded, not reversed here",
  partial_refund: "Partial refund",
  reversed_not_refunded: "Reversed here, not refunded",
  recorded_not_captured: "Recorded, not captured",
  missing_at_gateway: "Not in Razorpay's list",
  needs_review: "Parked for review",
};

function money(minor: number | null, currency: string | null) {
  return minor === null ? "—" : formatPrice(minor, currency ?? "INR");
}

const HOLDS_KEY = ["platform", "payment-holds"] as const;

// Institutions whose online payment is paused after repeated failed or invalid payments (card-testing
// defence). The pause lifts by itself; a Super Admin may lift it sooner. Already-made payments are unaffected.
const ONLINE_KEY = ["billing", "online-payments"];

const WEBHOOK_TEXT = {
  ok: "Razorpay's webhook is reaching us.",
  unused: "No online payment has been made yet.",
  never: "Online payments exist, but Razorpay's webhook has NEVER reached us. Check the webhook URL and secret in Razorpay and in Billing settings.",
  missing:
    "Payments were completed that the webhook did not report (found by the background check). Check the webhook URL and secret.",
} as const;

function OrderTimeline({ orderId }: { orderId: string }) {
  const q = useQuery({
    queryKey: [...ONLINE_KEY, "timeline", orderId],
    queryFn: () => getOnlinePaymentTimeline(orderId),
  });
  if (q.isError) return <p className="text-xs text-muted-foreground">History could not be loaded.</p>;
  return (
    <ol className="mt-1 space-y-0.5 text-xs text-muted-foreground">
      {(q.data ?? []).map((s, i) => (
        <li key={i}>
          {new Date(s.at).toLocaleString()}: {s.label}
        </li>
      ))}
    </ol>
  );
}

// Webhook health and the orders somebody started but did not finish. "Check now" asks Razorpay and
// settles the order if it was paid; "Cancel" closes it (after asking Razorpay first).
function OnlinePayments() {
  const { permissions } = useAuth();
  const queryClient = useQueryClient();
  const [open, setOpen] = useState<string | null>(null);
  const q = useQuery({ queryKey: ONLINE_KEY, queryFn: getOnlinePayments, refetchInterval: 30_000 });
  const refresh = () => void queryClient.invalidateQueries({ queryKey: ONLINE_KEY });
  const check = useMutation({ mutationFn: checkOnlinePayment, onSuccess: refresh });
  const cancel = useMutation({ mutationFn: cancelOnlinePayment, onSuccess: refresh });
  if (!q.data) return null;
  const { webhook, orders } = q.data;
  const canManage = can(permissions, "subscription.manage");
  const bad = webhook.status === "never" || webhook.status === "missing";
  return (
    <Card className="space-y-3 p-4">
      <div role={bad ? "alert" : undefined}>
        <h2 className="font-medium">
          Webhook <Badge tone={bad ? "danger" : "success"}>{webhook.status}</Badge>
        </h2>
        <p className="text-sm text-muted-foreground">
          {WEBHOOK_TEXT[webhook.status]}
          {webhook.last_received_at
            ? ` Last received ${new Date(webhook.last_received_at).toLocaleString()} (${webhook.received_24h} in the last 24 h).`
            : ""}
          {webhook.rescued_24h ? ` Found by the background check in the last 24 h: ${webhook.rescued_24h}.` : ""}
        </p>
      </div>
      {orders.length > 0 ? (
        <>
          <h3 className="text-sm font-medium">Unfinished online payments</h3>
          <ul className="divide-y text-sm">
            {orders.map((o) => (
              <li key={o.order_id} className="space-y-1 py-2">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <span>
                    {o.organization_name ?? o.organization_id.slice(0, 8)}: {o.title} (
                    {formatPrice(o.amount_minor, o.currency)})
                    <span className="ml-2 text-muted-foreground">
                      started {new Date(o.created_at).toLocaleTimeString()}, {o.status === "expired" ? "closed" : "open"}
                    </span>
                  </span>
                  <span className="flex gap-2">
                    <Button size="sm" variant="outline" onClick={() => setOpen(open === o.order_id ? null : o.order_id)}>
                      History
                    </Button>
                    {canManage ? (
                      <>
                        <Button size="sm" variant="outline" disabled={check.isPending} onClick={() => check.mutate(o.order_id)}>
                          Check now
                        </Button>
                        {o.status === "created" ? (
                          <Button size="sm" variant="outline" disabled={cancel.isPending} onClick={() => cancel.mutate(o.order_id)}>
                            Cancel
                          </Button>
                        ) : null}
                      </>
                    ) : null}
                  </span>
                </div>
                {open === o.order_id ? <OrderTimeline orderId={o.order_id} /> : null}
              </li>
            ))}
          </ul>
          {check.isSuccess ? (
            <p className="text-sm text-muted-foreground">
              {check.data.settled ? "That payment was found and settled." : "Razorpay has no completed payment for that order yet."}
            </p>
          ) : null}
          {check.isError || cancel.isError ? (
            <p role="alert" className="text-sm text-destructive">
              {String((check.error ?? cancel.error) instanceof Error ? (check.error ?? cancel.error)?.message : "The action failed")}
            </p>
          ) : null}
        </>
      ) : null}
    </Card>
  );
}

function PausedInstitutions() {
  const { permissions } = useAuth();
  const queryClient = useQueryClient();
  const holds = useQuery({
    queryKey: HOLDS_KEY,
    queryFn: getPaymentHolds,
    refetchInterval: 30_000,
  });
  const clear = useMutation({
    mutationFn: (organizationId: string) => clearPaymentHold(organizationId),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: HOLDS_KEY }),
  });
  if (!holds.data || holds.data.length === 0) return null;
  const canManage = can(permissions, "subscription.manage");
  return (
    <Card className="space-y-3 p-4" role="alert">
      <div>
        <h2 className="font-medium">Online payment paused</h2>
        <p className="text-sm text-muted-foreground">
          These institutions had several failed or invalid online payments in a short time, so
          starting a new online payment is paused for them. It lifts by itself.
        </p>
      </div>
      <ul className="divide-y text-sm">
        {holds.data.map((h) => (
          <li key={h.organization_id} className="flex items-center justify-between gap-4 py-2">
            <span>
              {h.organization_name ?? h.organization_id.slice(0, 8)}
              <span className="ml-2 text-muted-foreground">
                resumes in about {Math.max(1, Math.ceil(h.seconds_left / 60))} min
              </span>
            </span>
            {canManage ? (
              <Button
                size="sm"
                variant="outline"
                disabled={clear.isPending}
                onClick={() => clear.mutate(h.organization_id)}
              >
                Resume now
              </Button>
            ) : null}
          </li>
        ))}
      </ul>
      {clear.isError ? (
        <p role="alert" className="text-sm text-destructive">
          Could not resume online payment. Try again.
        </p>
      ) : null}
    </Card>
  );
}

export function ReconciliationPage() {
  const [days, setDays] = useState<number>(30);
  const query = useQuery({
    queryKey: ["platform", "reconciliation", days],
    queryFn: () => getReconciliation(days),
  });

  return (
    <div className="space-y-6">
      <PageHeader
        title="Reconciliation"
        description="Online payments here compared with Razorpay's own records. Nothing on this page changes anything: to reverse a payment, open its invoice."
        actions={
          <Button variant="outline" onClick={() => void query.refetch()}>
            Check again
          </Button>
        }
      />
      <OnlinePayments />
      <PausedInstitutions />
      <div className="flex flex-wrap gap-2" role="tablist" aria-label="Period">
        {PERIODS.map((p) => (
          <Button
            key={p}
            size="sm"
            variant={days === p ? "default" : "outline"}
            onClick={() => setDays(p)}
          >
            Last {p} days
          </Button>
        ))}
      </div>
      {query.isPending ? (
        <LoadingState label="Asking Razorpay…" rows={3} />
      ) : query.isError ? (
        <ErrorState error={query.error} onRetry={() => void query.refetch()} />
      ) : (
        <>
          <Card className="flex flex-wrap items-center gap-x-8 gap-y-2 p-4 text-sm">
            <span>
              Mode: <Badge tone="neutral">{query.data.mode}</Badge>
            </span>
            <span>Payments seen at Razorpay: {query.data.gateway_payments_seen}</span>
            <span>Matching: {query.data.matched}</span>
            <span>
              Needs action:{" "}
              <Badge tone={query.data.needs_action ? "danger" : "success"}>
                {query.data.needs_action}
              </Badge>
            </span>
          </Card>
          {query.data.truncated ? (
            <p role="alert" className="text-sm text-amber-700">
              Razorpay has more payments in this period than were checked. Choose a shorter period.
            </p>
          ) : null}
          {query.data.items.length === 0 ? (
            <EmptyState
              title="Everything matches"
              description="Every online payment in this period agrees with Razorpay."
            />
          ) : (
            <Card>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Finding</TableHead>
                    <TableHead>Payment</TableHead>
                    <TableHead>Invoice</TableHead>
                    <TableHead className="text-right">Razorpay</TableHead>
                    <TableHead className="text-right">Recorded here</TableHead>
                    <TableHead>What to do</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {query.data.items.map((i: ReconciliationItem, n: number) => (
                    <TableRow key={`${i.code}-${i.payment_id ?? i.order_id}-${n}`}>
                      <TableCell>
                        <Badge tone={i.severity === "action" ? "danger" : "neutral"}>
                          {LABEL[i.code] ?? i.code}
                        </Badge>
                      </TableCell>
                      <TableCell className="font-mono text-xs">{i.payment_id ?? "—"}</TableCell>
                      <TableCell className="font-mono">{i.invoice_number ?? "—"}</TableCell>
                      <TableCell className="text-right">
                        {money(i.gateway_amount_minor, i.currency)}
                        {i.gateway_refunded_minor ? (
                          <div className="text-xs text-muted-foreground">
                            refunded {money(i.gateway_refunded_minor, i.currency)}
                          </div>
                        ) : null}
                      </TableCell>
                      <TableCell className="text-right">
                        {money(i.console_amount_minor, i.currency)}
                      </TableCell>
                      <TableCell className="text-sm">{i.message}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </Card>
          )}
        </>
      )}
    </div>
  );
}
