import { useQuery } from "@tanstack/react-query";
import * as React from "react";
import { Link, useParams } from "react-router-dom";
import { Breadcrumbs, PageHeader } from "@/components/app/Common";
import { ErrorState } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { api } from "@/lib/api";
import { formatDateTime } from "@/lib/utils";
import { P } from "@/lib/permissions";
import { useAuth } from "@/stores/authStore";
import { PayInvoiceDialog, type PayableInvoice } from "./payment/PayInvoiceDialog";
import { PendingPayments } from "./payment/PendingPayments";
import { BuyPlanDialog } from "./payment/BuyPlanDialog";

/** Billing (institution admins only): the invoices the provider issued and the payments recorded
 *  on them. Read only: payments are recorded by the provider, never here. */
type Status = "issued" | "paid" | "overdue" | "void";
interface Invoice {
  id: string; number: string | null; status: Status; planName: string | null; currency: string;
  subtotalMinor: number; taxMinor: number; totalMinor: number; paidMinor: number; outstandingMinor: number;
  issuedAt: string | null; dueAt: string | null; paidAt: string | null; periodStart: string | null; periodEnd: string | null;
  payableOnline?: boolean;
}
interface InvoiceDetail extends Invoice {
  billTo: string | null; notes: string | null; voidReason: string | null;
  company: { section: "company" | "payment" | "footer"; label: string; value: string }[];
  lines: { id: string; description: string; quantity: number; unitMinor: number; amountMinor: number }[];
  taxes: { id: string; name: string; rateBp: number; amountMinor: number }[];
  payments: {
    id: string; amountMinor: number; paidOn: string; method: string; reference: string | null;
    note: string | null; reversesPaymentId: string | null; reversed: boolean; recordedAt: string;
  }[];
}

const VARIANT = { issued: "warning", paid: "success", overdue: "danger", void: "neutral" } as const;
const LABEL = { issued: "Unpaid", paid: "Paid", overdue: "Overdue", void: "Void" } as const;
const METHOD: Record<string, string> = {
  bank_transfer: "Bank transfer", cheque: "Cheque", cash: "Cash", card: "Card", upi: "UPI", other: "Other",
};

function money(minor: number, currency: string) {
  try { return new Intl.NumberFormat(undefined, { style: "currency", currency }).format(minor / 100); }
  catch { return `${(minor / 100).toFixed(2)} ${currency}`; }
}
const day = (v: string | null) => (v ? new Date(v).toLocaleDateString(undefined, { dateStyle: "medium" }) : "—");

export function BillingPage() {
  const canPay = useAuth((s) => s.can)(P.PLAN_PURCHASE);
  const [paying, setPaying] = React.useState<PayableInvoice | null>(null);
  const [resumeBuy, setResumeBuy] = React.useState<{ kind: "renew" | "change"; planId?: string } | null>(null);
  const query = useQuery({
    queryKey: ["/plan/invoices"],
    queryFn: async () => (await api.get<Invoice[]>("/plan/invoices")).data,
  });
  if (query.isError) return <ErrorState error={query.error} onRetry={() => void query.refetch()} />;
  const items = query.data;
  const unpaid = (items ?? []).filter((i) => i.status === "issued" || i.status === "overdue");
  return (
    <div className="space-y-6">
      <Breadcrumbs items={[{ label: "Institution" }, { label: "Billing" }]} />
      <PageHeader title="Billing" description="Invoices from your provider and the payments received against them. Pay online where you see Pay now, or use the details printed on the invoice and your provider records your payment." />
      {paying && <PayInvoiceDialog invoice={paying} onClose={() => setPaying(null)} />}
      {resumeBuy && <BuyPlanDialog kind={resumeBuy.kind} planId={resumeBuy.planId} onClose={() => setResumeBuy(null)} />}
      {canPay && <PendingPayments onResumePurchase={(kind, planId) => setResumeBuy({ kind, planId: kind === "renew" ? undefined : planId })} onResumeInvoice={(inv) => setPaying(inv)} />}
      {!items ? <Skeleton className="h-40" /> : items.length === 0 ? (
        <Card><CardContent className="p-6 text-sm text-muted-foreground">No invoices yet.</CardContent></Card>
      ) : (
        <>
          {unpaid.length > 0 && (
            <p className="text-sm">
              {unpaid.length} unpaid invoice{unpaid.length === 1 ? "" : "s"}: {unpaid.map((i) => `${i.number} (${money(i.outstandingMinor, i.currency)})`).join(", ")}.
            </p>
          )}
          <Card>
            <CardContent className="overflow-x-auto p-0">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b text-left text-xs uppercase text-muted-foreground">
                    <th className="p-3">Invoice</th><th className="p-3">Plan</th><th className="p-3">Issued</th>
                    <th className="p-3">Due</th><th className="p-3 text-right">Total</th>
                    <th className="p-3 text-right">Balance</th><th className="p-3">Status</th><th className="p-3"></th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((i) => (
                    <tr key={i.id} className="border-b last:border-0">
                      <td className="p-3 font-mono"><Link className="underline" to={`/app/billing/${i.id}`}>{i.number}</Link></td>
                      <td className="p-3">{i.planName ?? "—"}</td>
                      <td className="p-3">{day(i.issuedAt)}</td>
                      <td className="p-3">{day(i.dueAt)}</td>
                      <td className="p-3 text-right">{money(i.totalMinor, i.currency)}</td>
                      <td className="p-3 text-right">{money(i.status === "void" ? 0 : i.outstandingMinor, i.currency)}</td>
                      <td className="p-3"><Badge variant={VARIANT[i.status]}>{LABEL[i.status]}</Badge></td>
                      <td className="p-3 text-right">
                        {canPay && i.payableOnline ? <Button size="sm" onClick={() => setPaying(i)}>Pay now</Button> : null}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}

const PRINT_STYLE = `@media print {
  body * { visibility: hidden !important; }
  #invoice-print, #invoice-print * { visibility: visible !important; }
  #invoice-print { position: absolute; left: 0; top: 0; width: 100%; border: 0 !important; }
}`;

export function InvoicePage() {
  const { id = "" } = useParams();
  const canPay = useAuth((s) => s.can)(P.PLAN_PURCHASE);
  const [paying, setPaying] = React.useState(false);
  const query = useQuery({
    queryKey: ["/plan/invoices", id],
    queryFn: async () => (await api.get<InvoiceDetail>(`/plan/invoices/${id}`)).data,
  });
  if (query.isError) return <ErrorState error={query.error} onRetry={() => void query.refetch()} />;
  const inv = query.data;
  if (!inv) return <Skeleton className="h-64" />;
  const m = (minor: number) => money(minor, inv.currency);
  const section = (s: "company" | "payment" | "footer") => inv.company.filter((f) => f.section === s);
  return (
    <div className="space-y-6">
      <Breadcrumbs items={[{ label: "Institution" }, { label: "Billing", to: "/app/billing" }, { label: inv.number ?? "Invoice" }]} />
      <PageHeader title={`Invoice ${inv.number ?? ""}`} description={`${LABEL[inv.status]} · paid ${m(inv.paidMinor)} of ${m(inv.totalMinor)}`}
        actions={<div className="flex gap-2">
          {canPay && inv.payableOnline ? <Button onClick={() => setPaying(true)}>Pay now</Button> : null}
          <Button variant="outline" onClick={() => window.print()}>Print / save as PDF</Button>
        </div>} />
      {paying && <PayInvoiceDialog invoice={inv} onClose={() => setPaying(false)} />}
      <div id="invoice-print" className="space-y-6 rounded-lg border bg-card p-8 text-sm">
        <style>{PRINT_STYLE}</style>
        <div className="flex flex-wrap items-start justify-between gap-6">
          <div className="space-y-0.5">
            {section("company").map((f, i) => (
              <p key={i} className={i === 0 ? "text-lg font-semibold" : "whitespace-pre-wrap"}>
                {f.label ? <span className="text-muted-foreground">{f.label}: </span> : null}{f.value}
              </p>
            ))}
          </div>
          <div className="text-right">
            <p className="text-2xl font-semibold tracking-wide">INVOICE</p>
            <p className="font-mono">{inv.number}</p>
            {inv.status === "void" && <p className="font-semibold text-danger">VOID</p>}
            {inv.status === "paid" && <p className="font-semibold text-success">PAID</p>}
          </div>
        </div>
        <div className="grid gap-6 sm:grid-cols-2">
          <div>
            <p className="text-xs uppercase text-muted-foreground">Bill to</p>
            {inv.billTo ? <p className="whitespace-pre-wrap">{inv.billTo}</p> : <p>Your institution</p>}
          </div>
          <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-0.5 sm:justify-self-end">
            <dt className="text-muted-foreground">Issued</dt><dd>{day(inv.issuedAt)}</dd>
            <dt className="text-muted-foreground">Due</dt><dd>{day(inv.dueAt)}</dd>
            {(inv.periodStart || inv.periodEnd) && (<><dt className="text-muted-foreground">Period</dt><dd>{day(inv.periodStart)} – {day(inv.periodEnd)}</dd></>)}
          </dl>
        </div>
        <table className="w-full border-collapse">
          <thead><tr className="border-b text-left text-xs uppercase text-muted-foreground">
            <th className="py-2">Description</th><th className="py-2 text-right">Qty</th><th className="py-2 text-right">Unit price</th><th className="py-2 text-right">Amount</th>
          </tr></thead>
          <tbody>
            {inv.lines.map((l) => (
              <tr key={l.id} className="border-b"><td className="py-2">{l.description}</td><td className="py-2 text-right">{l.quantity}</td><td className="py-2 text-right">{m(l.unitMinor)}</td><td className="py-2 text-right">{m(l.amountMinor)}</td></tr>
            ))}
          </tbody>
        </table>
        <dl className="ml-auto grid max-w-xs grid-cols-[1fr_auto] gap-x-6 gap-y-1">
          <dt>Subtotal</dt><dd className="text-right">{m(inv.subtotalMinor)}</dd>
          {inv.taxes.map((t) => (
            <React.Fragment key={t.id}><dt>{t.name} ({(t.rateBp / 100).toFixed(2).replace(/\.00$/, "")}%)</dt><dd className="text-right">{m(t.amountMinor)}</dd></React.Fragment>
          ))}
          <dt className="border-t pt-1 font-semibold">Total</dt><dd className="border-t pt-1 text-right font-semibold">{m(inv.totalMinor)}</dd>
          <dt>Paid</dt><dd className="text-right">{m(inv.paidMinor)}</dd>
          <dt className="font-semibold">Amount due</dt><dd className="text-right font-semibold">{m(inv.status === "void" ? 0 : inv.outstandingMinor)}</dd>
        </dl>
        {inv.notes && <p className="whitespace-pre-wrap">{inv.notes}</p>}
        {section("payment").length > 0 && (
          <div className="space-y-0.5">
            <p className="text-xs uppercase text-muted-foreground">How to pay</p>
            {section("payment").map((f, i) => (<p key={i} className="whitespace-pre-wrap">{f.label ? <span className="text-muted-foreground">{f.label}: </span> : null}{f.value}</p>))}
          </div>
        )}
        {section("footer").map((f, i) => (<p key={i} className="whitespace-pre-wrap text-xs text-muted-foreground">{f.value}</p>))}
      </div>
      <Card>
        <CardContent className="p-4">
          <h2 className="mb-3 text-base font-semibold">Payments</h2>
          {inv.payments.length === 0 ? <p className="text-sm text-muted-foreground">No payments received yet.</p> : (
            <ul className="space-y-2 text-sm">
              {inv.payments.map((p) => (
                <li key={p.id} className="flex flex-wrap justify-between gap-2 border-b pb-2 last:border-0">
                  <span>{day(p.paidOn)} · {METHOD[p.method] ?? p.method}{p.reference ? ` · ${p.reference}` : ""}{p.reversesPaymentId ? " · reversal" : p.reversed ? " · reversed" : ""}</span>
                  <span className="font-medium">{m(p.amountMinor)}</span>
                </li>
              ))}
            </ul>
          )}
          <p className="mt-2 text-xs text-muted-foreground">Last updated {formatDateTime(inv.payments.at(-1)?.recordedAt ?? inv.issuedAt)}</p>
        </CardContent>
      </Card>
    </div>
  );
}
