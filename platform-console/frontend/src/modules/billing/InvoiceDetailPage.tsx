// One invoice (Phase 8a): the document, its payments, and the actions the status allows.
// Draft: edit lines and taxes, issue. Issued: record a payment, void. Payments are never edited or
// deleted: a mistake is reversed, which leaves both entries in the history.
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link, useParams } from "react-router";

import {
  getBillingConfig,
  getInvoice,
  type InvoiceDetail,
  type InvoiceLine,
  type InvoiceTax,
  issueInvoice,
  PAYMENT_METHODS,
  recordPayment,
  reversePayment,
  updateInvoiceDraft,
  voidInvoice,
} from "@/api/platform";
import { useAuth } from "@/auth/AuthProvider";
import { can } from "@/auth/permissions";
import { useNotify } from "@/components/shared/Notifications";
import { PageHeader } from "@/components/shared/PageHeader";
import { describeError, ErrorState, LoadingState } from "@/components/shared/States";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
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
import { formatDate, formatDateTime } from "@/lib/format";
import { INVOICES_KEY, STATUS_TONE } from "@/modules/billing/InvoicesPage";
import { InvoiceDocument } from "@/modules/billing/InvoiceDocument";
import { formatPrice } from "@/modules/plans/queries";

const ERRORS: Record<string, string> = {
  OVERPAYMENT: "That is more than the amount still due.",
  INVOICE_NOT_PAYABLE: "Payments can only be recorded on an issued, unpaid invoice.",
  INVOICE_HAS_PAYMENTS: "Reverse the payments before voiding this invoice.",
  INVOICE_NOT_DRAFT: "Only a draft can be edited or issued.",
  ALREADY_REVERSED: "That payment was already reversed.",
};

const today = () => new Date().toISOString().slice(0, 10);
const selectClass =
  "h-9 w-full rounded-md border border-input bg-transparent px-3 text-sm shadow-xs";

type Dialogs = "pay" | "void" | "edit" | { reverse: string } | null;

export function InvoiceDetailPage() {
  const { invoiceId = "" } = useParams();
  const { permissions } = useAuth();
  const notify = useNotify();
  const queryClient = useQueryClient();
  const [dialog, setDialog] = useState<Dialogs>(null);
  const key = [...INVOICES_KEY, invoiceId];
  const query = useQuery({ queryKey: key, queryFn: () => getInvoice(invoiceId) });
  const canManage = can(permissions, "subscription.manage");

  const issue = useMutation({
    mutationFn: () => issueInvoice(invoiceId),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: INVOICES_KEY });
      notify({ title: "Invoice issued", description: "The institution admins were e-mailed." });
    },
    onError: (err) => notify({ title: "Could not issue", description: describeError(err, ERRORS) }),
  });

  if (query.isPending) return <LoadingState label="Loading invoice…" rows={4} />;
  if (query.isError) return <ErrorState error={query.error} onRetry={() => void query.refetch()} />;
  const inv = query.data;
  const money = (minor: number) => formatPrice(minor, inv.currency);

  return (
    <div className="space-y-6">
      <PageHeader
        title={inv.number ? `Invoice ${inv.number}` : "Draft invoice"}
        description={`${inv.organization_name ?? "Institution"} · ${inv.plan_name ?? "Custom"}`}
        actions={
          <>
            <Link to="/invoices">
              <Button variant="outline">All invoices</Button>
            </Link>
            <Button variant="outline" onClick={() => window.print()}>
              Print / save as PDF
            </Button>
            {canManage && inv.stored_status === "draft" ? (
              <>
                <Button variant="outline" onClick={() => setDialog("edit")}>
                  Edit draft
                </Button>
                <Button onClick={() => issue.mutate()} disabled={issue.isPending}>
                  {issue.isPending ? "Issuing…" : "Issue invoice"}
                </Button>
              </>
            ) : null}
            {canManage && inv.stored_status === "issued" ? (
              <Button onClick={() => setDialog("pay")}>Record payment</Button>
            ) : null}
            {canManage && inv.stored_status !== "void" && inv.paid_minor === 0 ? (
              <Button variant="outline" onClick={() => setDialog("void")}>
                Void
              </Button>
            ) : null}
          </>
        }
      />
      <div className="flex flex-wrap items-center gap-3 text-sm">
        <Badge tone={STATUS_TONE[inv.status]}>{inv.status}</Badge>
        <span>
          Paid {money(inv.paid_minor)} of {money(inv.total_minor)}
        </span>
        {inv.request_id ? (
          <Link className="underline" to="/plan-requests">
            Plan request
          </Link>
        ) : null}
        {inv.void_reason ? (
          <span className="text-muted-foreground">Void: {inv.void_reason}</span>
        ) : null}
      </div>

      <InvoiceDocument invoice={inv} />

      <Card className="p-4">
        <h2 className="mb-3 text-base font-semibold">Payments</h2>
        {inv.payments.length === 0 ? (
          <p className="text-sm text-muted-foreground">No payments recorded.</p>
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Date</TableHead>
                <TableHead>Method</TableHead>
                <TableHead>Reference</TableHead>
                <TableHead className="text-right">Amount</TableHead>
                <TableHead>Recorded</TableHead>
                <TableHead />
              </TableRow>
            </TableHeader>
            <TableBody>
              {inv.payments.map((p) => (
                <TableRow key={p.id}>
                  <TableCell>{formatDate(p.paid_on)}</TableCell>
                  <TableCell>
                    {PAYMENT_METHODS.find((m) => m.value === p.method)?.label ?? p.method}
                  </TableCell>
                  <TableCell>
                    {p.reference ?? "—"}
                    {p.note ? <p className="text-xs text-muted-foreground">{p.note}</p> : null}
                  </TableCell>
                  <TableCell className="text-right">{money(p.amount_minor)}</TableCell>
                  <TableCell>
                    {formatDateTime(p.recorded_at)}
                    {p.reverses_payment_id ? (
                      <p className="text-xs text-muted-foreground">Reversal</p>
                    ) : p.reversed ? (
                      <p className="text-xs text-muted-foreground">Reversed</p>
                    ) : null}
                  </TableCell>
                  <TableCell className="text-right">
                    {canManage &&
                    inv.stored_status !== "void" &&
                    !p.reverses_payment_id &&
                    !p.reversed ? (
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => setDialog({ reverse: p.id })}
                      >
                        Reverse
                      </Button>
                    ) : null}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </Card>

      {dialog === "pay" ? <PayDialog invoice={inv} onClose={() => setDialog(null)} /> : null}
      {dialog === "void" ? <ReasonDialog invoice={inv} onClose={() => setDialog(null)} /> : null}
      {dialog === "edit" ? <EditDialog invoice={inv} onClose={() => setDialog(null)} /> : null}
      {typeof dialog === "object" && dialog ? (
        <ReasonDialog invoice={inv} paymentId={dialog.reverse} onClose={() => setDialog(null)} />
      ) : null}
    </div>
  );
}

function useRefresh() {
  const queryClient = useQueryClient();
  return () => void queryClient.invalidateQueries({ queryKey: INVOICES_KEY });
}

function PayDialog({ invoice, onClose }: { invoice: InvoiceDetail; onClose: () => void }) {
  const refresh = useRefresh();
  const [amount, setAmount] = useState((invoice.outstanding_minor / 100).toFixed(2));
  const [paidOn, setPaidOn] = useState(today());
  const [method, setMethod] = useState("bank_transfer");
  const [reference, setReference] = useState("");
  const [note, setNote] = useState("");
  const [error, setError] = useState<string | null>(null);
  const run = useMutation({
    mutationFn: () =>
      recordPayment(invoice.id, {
        amount_minor: Math.round(Number(amount) * 100),
        paid_on: paidOn,
        method,
        reference: reference.trim() || null,
        note: note.trim() || null,
      }),
  });
  async function submit() {
    setError(null);
    if (!(Number(amount) > 0)) return setError("Enter the amount received.");
    try {
      await run.mutateAsync();
      refresh();
      onClose();
    } catch (err) {
      setError(describeError(err, ERRORS) || "Could not record the payment.");
    }
  }
  return (
    <Dialog open onOpenChange={(open) => (!open ? onClose() : undefined)}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Record a payment</DialogTitle>
          <DialogDescription>
            Still due: {formatPrice(invoice.outstanding_minor, invoice.currency)}. A part payment is
            fine. When the invoice is fully paid, a plan request waiting for it is applied.
          </DialogDescription>
        </DialogHeader>
        <div className="grid gap-3 sm:grid-cols-2">
          <div className="space-y-1.5">
            <Label htmlFor="pay-amount">Amount ({invoice.currency})</Label>
            <Input
              id="pay-amount"
              inputMode="decimal"
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="pay-date">Date received</Label>
            <Input
              id="pay-date"
              type="date"
              max={today()}
              value={paidOn}
              onChange={(e) => setPaidOn(e.target.value)}
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="pay-method">Method</Label>
            <select
              id="pay-method"
              className={selectClass}
              value={method}
              onChange={(e) => setMethod(e.target.value)}
            >
              {PAYMENT_METHODS.map((m) => (
                <option key={m.value} value={m.value}>
                  {m.label}
                </option>
              ))}
            </select>
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="pay-ref">Reference</Label>
            <Input
              id="pay-ref"
              value={reference}
              maxLength={200}
              onChange={(e) => setReference(e.target.value)}
            />
          </div>
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="pay-note">Note (optional)</Label>
          <Textarea
            id="pay-note"
            value={note}
            maxLength={1000}
            onChange={(e) => setNote(e.target.value)}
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
          <Button onClick={() => void submit()} disabled={run.isPending}>
            {run.isPending ? "Saving…" : "Record payment"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

// Void the invoice, or (with `paymentId`) reverse one payment. Both need a reason.
function ReasonDialog({
  invoice,
  paymentId,
  onClose,
}: {
  invoice: InvoiceDetail;
  paymentId?: string;
  onClose: () => void;
}) {
  const refresh = useRefresh();
  const [reason, setReason] = useState("");
  const [error, setError] = useState<string | null>(null);
  const run = useMutation({
    mutationFn: () =>
      paymentId
        ? reversePayment(invoice.id, paymentId, reason.trim())
        : voidInvoice(invoice.id, reason.trim()),
  });
  async function submit() {
    setError(null);
    if (reason.trim().length < 3) return setError("Give a short reason (3 characters or more).");
    try {
      await run.mutateAsync();
      refresh();
      onClose();
    } catch (err) {
      setError(describeError(err, ERRORS) || "Could not save that.");
    }
  }
  return (
    <Dialog open onOpenChange={(open) => (!open ? onClose() : undefined)}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{paymentId ? "Reverse payment" : "Void invoice"}</DialogTitle>
          <DialogDescription>
            {paymentId
              ? "A reversal entry is added; the original stays in the history."
              : "A voided invoice keeps its number. A plan request waiting for it is closed."}
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-1.5">
          <Label htmlFor="reason">Reason</Label>
          <Textarea
            id="reason"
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
          <Button variant="destructive" onClick={() => void submit()} disabled={run.isPending}>
            {run.isPending ? "Saving…" : paymentId ? "Reverse payment" : "Void invoice"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

function EditDialog({ invoice, onClose }: { invoice: InvoiceDetail; onClose: () => void }) {
  const refresh = useRefresh();
  const settings = useQuery({
    queryKey: ["platform", "billing-config"],
    queryFn: getBillingConfig,
  });
  const [lines, setLines] = useState<
    Array<{ description: string; quantity: string; amount: string }>
  >(
    invoice.lines.map((l) => ({
      description: l.description,
      quantity: String(l.quantity),
      amount: (l.unit_minor / 100).toFixed(2),
    })),
  );
  const [taxes, setTaxes] = useState<InvoiceTax[]>(
    invoice.taxes.map((t) => ({ name: t.name, rate_bp: t.rate_bp })),
  );
  const [notes, setNotes] = useState(invoice.notes ?? "");
  const [billTo, setBillTo] = useState(invoice.bill_to ?? "");
  const [error, setError] = useState<string | null>(null);
  const run = useMutation({
    mutationFn: () =>
      updateInvoiceDraft(invoice.id, {
        lines: lines.map<InvoiceLine>((l) => ({
          description: l.description.trim(),
          quantity: Math.max(1, Math.round(Number(l.quantity) || 1)),
          unit_minor: Math.round(Number(l.amount) * 100),
        })),
        taxes,
        bill_to: billTo.trim() || null,
        notes: notes.trim() || null,
        period_start: invoice.period_start,
        period_end: invoice.period_end,
      }),
  });
  async function submit() {
    setError(null);
    if (lines.some((l) => !l.description.trim() || !(Number(l.amount) >= 0))) {
      return setError("Every line needs a description and an amount.");
    }
    try {
      await run.mutateAsync();
      refresh();
      onClose();
    } catch (err) {
      setError(describeError(err, ERRORS) || "Could not save the draft.");
    }
  }
  const unusedTaxes = (settings.data?.taxes ?? []).filter(
    (t) => !taxes.some((x) => x.name === t.name),
  );
  return (
    <Dialog open onOpenChange={(open) => (!open ? onClose() : undefined)}>
      <DialogContent className="max-w-2xl">
        <DialogHeader>
          <DialogTitle>Edit draft</DialogTitle>
          <DialogDescription>
            Lines and taxes can only change while the invoice is a draft.
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-2">
          {lines.map((l, i) => (
            <div key={i} className="grid grid-cols-[1fr_4rem_7rem_auto] gap-2">
              <Input
                aria-label="Description"
                value={l.description}
                maxLength={300}
                onChange={(e) =>
                  setLines(
                    lines.map((x, j) => (j === i ? { ...x, description: e.target.value } : x)),
                  )
                }
              />
              <Input
                aria-label="Quantity"
                inputMode="numeric"
                value={l.quantity}
                onChange={(e) =>
                  setLines(lines.map((x, j) => (j === i ? { ...x, quantity: e.target.value } : x)))
                }
              />
              <Input
                aria-label="Unit price"
                inputMode="decimal"
                value={l.amount}
                onChange={(e) =>
                  setLines(lines.map((x, j) => (j === i ? { ...x, amount: e.target.value } : x)))
                }
              />
              <Button
                variant="outline"
                size="sm"
                disabled={lines.length === 1}
                onClick={() => setLines(lines.filter((_, j) => j !== i))}
              >
                Remove
              </Button>
            </div>
          ))}
          <Button
            variant="outline"
            size="sm"
            onClick={() => setLines([...lines, { description: "", quantity: "1", amount: "0.00" }])}
          >
            Add line
          </Button>
        </div>
        <div className="space-y-2">
          <p className="text-sm font-medium">Taxes</p>
          {taxes.map((t, i) => (
            <div key={i} className="flex items-center gap-2 text-sm">
              <span className="flex-1">
                {t.name} ({(t.rate_bp / 100).toFixed(2)}%)
              </span>
              <Button
                size="sm"
                variant="outline"
                onClick={() => setTaxes(taxes.filter((_, j) => j !== i))}
              >
                Remove
              </Button>
            </div>
          ))}
          {unusedTaxes.map((t) => (
            <Button
              key={t.name}
              size="sm"
              variant="outline"
              onClick={() => setTaxes([...taxes, { name: t.name, rate_bp: t.rate_bp }])}
            >
              Add {t.name}
            </Button>
          ))}
          {taxes.length === 0 && unusedTaxes.length === 0 ? (
            <p className="text-xs text-muted-foreground">
              No tax. Taxes are set in Billing settings.
            </p>
          ) : null}
        </div>
        <div className="grid gap-3 sm:grid-cols-2">
          <div className="space-y-1.5">
            <Label htmlFor="bill-to">Bill to (extra address lines)</Label>
            <Textarea
              id="bill-to"
              value={billTo}
              maxLength={1000}
              onChange={(e) => setBillTo(e.target.value)}
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="inv-notes">Notes</Label>
            <Textarea
              id="inv-notes"
              value={notes}
              maxLength={2000}
              onChange={(e) => setNotes(e.target.value)}
            />
          </div>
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
          <Button onClick={() => void submit()} disabled={run.isPending}>
            {run.isPending ? "Saving…" : "Save draft"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
