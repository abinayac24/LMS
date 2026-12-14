// The printable invoice: company lines, bill-to, lines, taxes, totals, payments and footer lines.
// It only shows what the invoice carries (the company lines were copied onto it when it was issued).
import type { InvoiceDetail } from "@/api/platform";
import { formatDate } from "@/lib/format";
import { formatPrice } from "@/modules/plans/queries";

export const PRINT_STYLE = `
@media print {
  body * { visibility: hidden !important; }
  #invoice-print, #invoice-print * { visibility: visible !important; }
  #invoice-print { position: absolute; left: 0; top: 0; width: 100%; border: 0 !important; box-shadow: none !important; }
}`;

const pct = (bp: number) => `${(bp / 100).toFixed(2).replace(/\.00$/, "")}%`;

export function InvoiceDocument({ invoice }: { invoice: InvoiceDetail }) {
  const money = (minor: number) => formatPrice(minor, invoice.currency);
  const company = invoice.company.filter((f) => f.section === "company");
  const payment = invoice.company.filter((f) => f.section === "payment");
  const footer = invoice.company.filter((f) => f.section === "footer");
  return (
    <div id="invoice-print" className="space-y-6 rounded-lg border bg-card p-8 text-sm">
      <style>{PRINT_STYLE}</style>
      <div className="flex flex-wrap items-start justify-between gap-6">
        <div className="space-y-0.5">
          {company.map((f, i) => (
            <p key={i} className={i === 0 ? "text-lg font-semibold" : "whitespace-pre-wrap"}>
              {f.label ? <span className="text-muted-foreground">{f.label}: </span> : null}
              {f.value}
            </p>
          ))}
        </div>
        <div className="text-right">
          <p className="text-2xl font-semibold tracking-wide">INVOICE</p>
          <p className="font-mono">{invoice.number ?? "Draft"}</p>
          {invoice.status === "void" ? <p className="font-semibold text-danger">VOID</p> : null}
          {invoice.status === "paid" ? <p className="font-semibold text-success">PAID</p> : null}
        </div>
      </div>

      <div className="grid gap-6 sm:grid-cols-2">
        <div>
          <p className="text-xs uppercase text-muted-foreground">Bill to</p>
          <p className="font-medium">{invoice.organization_name ?? invoice.organization_id}</p>
          {invoice.bill_to ? <p className="whitespace-pre-wrap">{invoice.bill_to}</p> : null}
        </div>
        <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-0.5 sm:justify-self-end">
          <dt className="text-muted-foreground">Issued</dt>
          <dd>{formatDate(invoice.issued_at)}</dd>
          <dt className="text-muted-foreground">Due</dt>
          <dd>{formatDate(invoice.due_at)}</dd>
          {invoice.period_start || invoice.period_end ? (
            <>
              <dt className="text-muted-foreground">Period</dt>
              <dd>
                {formatDate(invoice.period_start)} – {formatDate(invoice.period_end)}
              </dd>
            </>
          ) : null}
        </dl>
      </div>

      <table className="w-full border-collapse">
        <thead>
          <tr className="border-b text-left text-xs uppercase text-muted-foreground">
            <th className="py-2">Description</th>
            <th className="py-2 text-right">Qty</th>
            <th className="py-2 text-right">Unit price</th>
            <th className="py-2 text-right">Amount</th>
          </tr>
        </thead>
        <tbody>
          {invoice.lines.map((l, i) => (
            <tr key={l.id ?? i} className="border-b">
              <td className="py-2">{l.description}</td>
              <td className="py-2 text-right">{l.quantity}</td>
              <td className="py-2 text-right">{money(l.unit_minor)}</td>
              <td className="py-2 text-right">
                {money(l.amount_minor ?? l.quantity * l.unit_minor)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      <dl className="ml-auto grid max-w-xs grid-cols-[1fr_auto] gap-x-6 gap-y-1">
        <dt>Subtotal</dt>
        <dd className="text-right">{money(invoice.subtotal_minor)}</dd>
        {invoice.taxes.map((t, i) => (
          <div key={t.id ?? i} className="contents">
            <dt>
              {t.name} ({pct(t.rate_bp)})
            </dt>
            <dd className="text-right">{money(t.amount_minor ?? 0)}</dd>
          </div>
        ))}
        <dt className="border-t pt-1 font-semibold">Total</dt>
        <dd className="border-t pt-1 text-right font-semibold">{money(invoice.total_minor)}</dd>
        <dt>Paid</dt>
        <dd className="text-right">{money(invoice.paid_minor)}</dd>
        <dt className="font-semibold">Amount due</dt>
        <dd className="text-right font-semibold">
          {money(invoice.status === "void" ? 0 : invoice.outstanding_minor)}
        </dd>
      </dl>

      {invoice.notes ? <p className="whitespace-pre-wrap">{invoice.notes}</p> : null}
      {payment.length > 0 ? (
        <div className="space-y-0.5">
          <p className="text-xs uppercase text-muted-foreground">How to pay</p>
          {payment.map((f, i) => (
            <p key={i} className="whitespace-pre-wrap">
              {f.label ? <span className="text-muted-foreground">{f.label}: </span> : null}
              {f.value}
            </p>
          ))}
        </div>
      ) : null}
      {footer.map((f, i) => (
        <p key={i} className="whitespace-pre-wrap text-xs text-muted-foreground">
          {f.value}
        </p>
      ))}
    </div>
  );
}
