import { useMemo } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { useAuth } from "@/stores/authStore";
import { PaymentStage } from "./PaymentStage";
import { createRazorpayGateway } from "./razorpayGateway";
import type { StageOrder } from "./types";

export interface PayableInvoice {
  id: string;
  number: string | null;
  planName: string | null;
  currency: string;
  outstandingMinor: number;
}

function money(minor: number, currency: string) {
  try {
    return new Intl.NumberFormat(undefined, { style: "currency", currency }).format(minor / 100);
  } catch {
    return `${(minor / 100).toFixed(2)} ${currency}`;
  }
}

/** Full-screen payment for one issued invoice (Way 1). Closing it refreshes the plan and billing data. */
export function PayInvoiceDialog({ invoice, onClose }: { invoice: PayableInvoice; onClose: () => void }) {
  const qc = useQueryClient();
  const session = useAuth((s) => s.session);
  const institution = session?.tenant.name ?? "Your institution";
  const payer = session?.user;

  const gateway = useMemo(
    () =>
      createRazorpayGateway({
        invoiceId: invoice.id,
        institution,
        payer: { name: payer?.fullName ?? "", email: payer?.email ?? "" },
      }),
    [invoice.id, institution, payer?.fullName, payer?.email],
  );

  const total = money(invoice.outstandingMinor, invoice.currency);
  const order: StageOrder = {
    institution,
    title: invoice.planName ? `${invoice.planName} plan` : "Invoice payment",
    invoiceNumber: invoice.number,
    lines: [{ label: `Invoice ${invoice.number ?? ""}`.trim(), amount: total }],
    total,
    currency: invoice.currency,
  };

  const finish = () => {
    void qc.invalidateQueries({ queryKey: ["/plan/invoices"] });
    void qc.invalidateQueries({ queryKey: ["/plan/overview"] });
    onClose();
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Pay invoice"
      className="fixed inset-0 z-50 flex items-center justify-center overflow-auto bg-background/95 p-4"
    >
      <PaymentStage order={order} gateway={gateway} onBack={onClose} onFinished={finish} />
    </div>
  );
}
