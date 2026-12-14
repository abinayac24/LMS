import { useMemo, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle } from "lucide-react";
import { ErrorState } from "@/components/app/States";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { api } from "@/lib/api";
import { useAuth } from "@/stores/authStore";
import { PaymentStage } from "./PaymentStage";
import { createRazorpayGateway } from "./razorpayGateway";
import type { StageOrder } from "./types";

interface Summary {
  planId: string;
  planName: string;
  kind: "renew" | "change";
  currency: string;
  termSeconds: number | null;
  subtotalMinor: number;
  taxes: { name: string; rateBp: number; amountMinor: number }[];
  taxMinor: number;
  totalMinor: number;
  canPay: boolean;
  refusals: { code: string; message: string }[];
  openPurchase?: { planId: string; planName: string; kind: "renew" | "change"; amountMinor: number; currency: string } | null;
}

function money(minor: number, currency: string) {
  try {
    return new Intl.NumberFormat(undefined, { style: "currency", currency }).format(minor / 100);
  } catch {
    return `${(minor / 100).toFixed(2)} ${currency}`;
  }
}

/**
 * Self-serve "Buy now" (Phase 8b-4). Step 1 is the order summary (price, tax, total and, when the
 * purchase is not allowed, EVERY reason why); step 2 is the same payment stage as an invoice payment.
 * Nothing is invoiced until the money is confirmed. The amounts always come from the server.
 */
export function BuyPlanDialog({
  kind,
  planId,
  onClose,
}: {
  kind: "renew" | "change";
  planId?: string;
  onClose: () => void;
}) {
  const qc = useQueryClient();
  const session = useAuth((s) => s.session);
  const institution = session?.tenant.name ?? "Your institution";
  const payer = session?.user;
  const [paying, setPaying] = useState(false);

  const summary = useQuery({
    queryKey: ["/plan/purchases/summary", kind, planId],
    queryFn: async () => (await api.post<Summary>("/plan/purchases/summary", { kind, planId })).data,
    gcTime: 0,
  });

  const gateway = useMemo(
    () =>
      createRazorpayGateway({
        purchase: { kind, planId },
        institution,
        payer: { name: payer?.fullName ?? "", email: payer?.email ?? "" },
      }),
    [kind, planId, institution, payer?.fullName, payer?.email],
  );

  const finish = () => {
    void qc.invalidateQueries({ queryKey: ["/plan/invoices"] });
    void qc.invalidateQueries({ queryKey: ["/plan/overview"] });
    onClose();
  };

  const s = summary.data;
  const order: StageOrder | null = s
    ? {
        institution,
        title: `${s.planName} plan${s.kind === "renew" ? " (renewal)" : ""}`,
        invoiceNumber: null,
        lines: [
          { label: `${s.planName} plan`, amount: money(s.subtotalMinor, s.currency) },
          ...s.taxes.map((t) => ({
            label: `${t.name} (${(t.rateBp / 100).toFixed(2)}%)`,
            amount: money(t.amountMinor, s.currency),
          })),
        ],
        total: money(s.totalMinor, s.currency),
        currency: s.currency,
      }
    : null;

  if (paying && order) {
    return (
      <div role="dialog" aria-modal="true" aria-label="Pay for plan" className="fixed inset-0 z-50 flex items-center justify-center overflow-auto bg-background/95 p-4">
        <PaymentStage order={order} gateway={gateway} onBack={() => setPaying(false)} onFinished={finish} />
      </div>
    );
  }

  return (
    <div role="dialog" aria-modal="true" aria-label="Order summary" className="fixed inset-0 z-50 flex items-center justify-center overflow-auto bg-background/80 p-4">
      <div className="w-full max-w-md space-y-4 rounded-lg border border-border bg-card p-6 shadow-lg">
        <h2 className="text-lg font-semibold">Order summary</h2>
        {summary.isError ? (
          <ErrorState error={summary.error} onRetry={() => void summary.refetch()} />
        ) : !s || !order ? (
          <Skeleton className="h-40" />
        ) : (
          <>
            <p className="text-sm text-muted-foreground">
              {s.kind === "renew" ? "Renew" : "Change to"} <strong className="text-foreground">{s.planName}</strong>. Your plan
              {s.kind === "renew" ? " is extended from its current end date." : " starts as soon as the payment is confirmed."}
            </p>
            <dl className="space-y-1 text-sm">
              {order.lines.map((l) => (
                <div key={l.label} className="flex justify-between">
                  <dt className="text-muted-foreground">{l.label}</dt>
                  <dd className="tabular-nums">{l.amount}</dd>
                </div>
              ))}
              <div className="flex justify-between border-t border-border pt-2 font-semibold">
                <dt>Total</dt>
                <dd className="tabular-nums">{order.total}</dd>
              </div>
            </dl>
            {s.openPurchase && (s.openPurchase.planId !== s.planId || s.openPurchase.kind !== s.kind) && (
              <p className="rounded-md bg-warning-subtle p-3 text-sm text-warning-text">
                You have an unfinished payment for {s.openPurchase.planName} ({money(s.openPurchase.amountMinor, s.openPurchase.currency)}).
                Continuing cancels it, unless it was already paid, in which case it is confirmed instead.
              </p>
            )}
            {!s.canPay && (
              <ul className="space-y-1 rounded-md bg-warning-subtle p-3 text-sm text-warning-text">
                {s.refusals.map((r) => (
                  <li key={r.code} className="flex gap-2">
                    <AlertTriangle className="mt-0.5 size-4 shrink-0" aria-hidden />
                    <span>{r.message}</span>
                  </li>
                ))}
              </ul>
            )}
          </>
        )}
        <div className="flex justify-end gap-2">
          <Button variant="outline" onClick={onClose}>Close</Button>
          <Button disabled={!s?.canPay} onClick={() => setPaying(true)}>Continue to payment</Button>
        </div>
      </div>
    </div>
  );
}
