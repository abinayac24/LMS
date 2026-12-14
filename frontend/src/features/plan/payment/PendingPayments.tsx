import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2 } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { api, errorMessage } from "@/lib/api";
import { useAuth } from "@/stores/authStore";
import type { PayableInvoice } from "./PayInvoiceDialog";
import { useRefreshOnPaymentChange } from "./paymentSync";

export interface OpenPayment {
  type: "purchase" | "invoice";
  orderId: string;
  title: string;
  planId?: string;
  planName?: string;
  kind?: "renew" | "change";
  invoiceId?: string;
  invoiceNumber?: string;
  amountMinor: number;
  currency: string;
  expiresAt: string;
}

/** One request feeds both lists (unfinished payments and the ones that just completed). */
export const OPEN_PAYMENTS_KEY = ["/plan/payments/pending"];
interface Pending {
  open: OpenPayment[];
  recent: RecentPayment[];
}
function usePending() {
  return useQuery({
    queryKey: OPEN_PAYMENTS_KEY,
    queryFn: async () => (await api.get<Pending>("/plan/payments/pending")).data,
    refetchInterval: 60_000,
    retry: false,
  });
}
const SEEN = "lms.plan.seenPayments";

interface RecentPayment {
  orderId: string;
  title: string;
  amountMinor: number;
  currency: string;
  paidAt: string | null;
  invoiceNumber: string | null;
}
interface Step {
  at: string;
  label: string;
}

function seen(): string[] {
  try {
    return JSON.parse(localStorage.getItem(SEEN) ?? "[]") as string[];
  } catch {
    return [];
  }
}

/** The steps of one payment, in plain words (loaded only when asked for). */
function Timeline({ orderId }: { orderId: string }) {
  const q = useQuery({
    queryKey: ["/plan/payments/timeline", orderId],
    queryFn: async () => (await api.get<Step[]>(`/plan/payments/${orderId}/timeline`)).data,
  });
  if (q.isError) return <p className="text-xs text-muted-foreground">The history could not be loaded.</p>;
  return (
    <ol className="mt-1 space-y-0.5 text-xs text-muted-foreground">
      {(q.data ?? []).map((s, i) => (
        <li key={i}>
          {new Date(s.at).toLocaleTimeString(undefined, { timeStyle: "short" })}: {s.label}
        </li>
      ))}
    </ol>
  );
}

/** A payment that completed while the payer was away (closed tab, another window): say so, once. */
function RecentlyPaid() {
  const [dismissed, setDismissed] = useState<string[]>(seen);
  const [open, setOpen] = useState<string | null>(null);
  const q = usePending();
  const items = (q.data?.recent ?? []).filter((p) => !dismissed.includes(p.orderId));
  // A payment finished while this page did not know: the banner and restrictions may still be the old ones.
  const unseen = items.map((p) => p.orderId).join(",");
  useEffect(() => {
    if (unseen) void useAuth.getState().refreshEntitlements("current");
  }, [unseen]);
  if (items.length === 0) return null;
  const dismiss = (id: string) => {
    const next = [...seen(), id].slice(-50);
    localStorage.setItem(SEEN, JSON.stringify(next));
    setDismissed(next);
  };
  return (
    <div className="space-y-2">
      {items.map((p) => (
        <div key={p.orderId} className="flex flex-wrap items-start justify-between gap-3 rounded-md border border-success bg-success-subtle p-3 text-sm">
          <div className="flex gap-2">
            <CheckCircle2 className="mt-0.5 size-4 shrink-0 text-success-text" aria-hidden />
            <div>
              <p className="font-medium">
                Payment received: {p.title} ({money(p.amountMinor, p.currency)})
                {p.invoiceNumber ? `, invoice ${p.invoiceNumber}` : ""}
              </p>
              <button type="button" className="text-xs underline" onClick={() => setOpen(open === p.orderId ? null : p.orderId)}>
                {open === p.orderId ? "Hide details" : "What happened"}
              </button>
              {open === p.orderId && <Timeline orderId={p.orderId} />}
            </div>
          </div>
          <Button size="sm" variant="outline" onClick={() => dismiss(p.orderId)}>Dismiss</Button>
        </div>
      ))}
    </div>
  );
}

function money(minor: number, currency: string) {
  try {
    return new Intl.NumberFormat(undefined, { style: "currency", currency }).format(minor / 100);
  } catch {
    return `${(minor / 100).toFixed(2)} ${currency}`;
  }
}

/**
 * Unfinished online payments (the payer refreshed, closed the tab or lost the connection before the
 * payment window finished). The server is the source of truth: Resume continues the SAME order, Cancel
 * closes it (the server first asks the payment service whether it was paid after all).
 */
export function PendingPayments({
  onResumePurchase,
  onResumeInvoice,
}: {
  onResumePurchase: (kind: "renew" | "change", planId: string) => void;
  onResumeInvoice: (invoice: PayableInvoice) => void;
}) {
  const qc = useQueryClient();
  useRefreshOnPaymentChange(qc);
  const [details, setDetails] = useState<string | null>(null);
  const query = usePending();
  const cancel = useMutation({
    mutationFn: (orderId: string) => api.post(`/plan/payments/${orderId}/cancel`),
    onSuccess: () => {
      toast.success("Payment cancelled");
      void qc.invalidateQueries({ queryKey: OPEN_PAYMENTS_KEY });
      void qc.invalidateQueries({ queryKey: ["/plan/overview"] });
    },
    onError: (e) => {
      toast.error(errorMessage(e));
      void qc.invalidateQueries({ queryKey: OPEN_PAYMENTS_KEY });
    },
  });
  const items = query.data?.open ?? [];
  return (
    <div className="space-y-2">
      <RecentlyPaid />
      {items.map((p) => {
        const mins = Math.max(0, Math.round((new Date(p.expiresAt).getTime() - Date.now()) / 60000));
        return (
          <div key={p.orderId} className="flex flex-wrap items-center justify-between gap-3 rounded-md border border-warning bg-warning-subtle p-3 text-sm">
            <div className="flex gap-2">
              <AlertTriangle className="mt-0.5 size-4 shrink-0 text-warning-text" aria-hidden />
              <div>
                <p className="font-medium">Unfinished payment: {p.title} ({money(p.amountMinor, p.currency)})</p>
                <p className="text-xs text-muted-foreground">
                  If you already paid, it will be confirmed automatically within a minute or two. Otherwise resume or cancel it
                  {mins > 0 ? ` (it closes by itself in about ${mins} min)` : ""}.
                </p>
                <button type="button" className="text-xs underline" onClick={() => setDetails(details === p.orderId ? null : p.orderId)}>
                  {details === p.orderId ? "Hide details" : "What happened"}
                </button>
                {details === p.orderId && <Timeline orderId={p.orderId} />}
              </div>
            </div>
            <div className="flex gap-2">
              <Button
                size="sm"
                onClick={() =>
                  p.type === "purchase" && p.kind && p.planId
                    ? onResumePurchase(p.kind, p.planId)
                    : p.invoiceId &&
                      onResumeInvoice({
                        id: p.invoiceId,
                        number: p.invoiceNumber ?? null,
                        planName: null,
                        currency: p.currency,
                        outstandingMinor: p.amountMinor,
                      })
                }
              >
                Resume payment
              </Button>
              <Button size="sm" variant="outline" disabled={cancel.isPending} onClick={() => cancel.mutate(p.orderId)}>
                Cancel payment
              </Button>
            </div>
          </div>
        );
      })}
    </div>
  );
}
