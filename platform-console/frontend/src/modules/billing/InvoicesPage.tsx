// Invoices (Phase 8a): every invoice, filterable; a new draft or issued invoice for an institution.
// Viewing needs `subscription.view`; creating needs `subscription.manage` (the server enforces it).
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link, useNavigate } from "react-router";

import {
  createInvoice,
  type InvoiceStatus,
  listInvoices,
  listOrganizations,
  listPlans,
} from "@/api/platform";
import { useAuth } from "@/auth/AuthProvider";
import { can } from "@/auth/permissions";
import { PageHeader } from "@/components/shared/PageHeader";
import { describeError, EmptyState, ErrorState, LoadingState } from "@/components/shared/States";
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
} from "@/components/ui/primitives";
import { formatDate } from "@/lib/format";
import { formatPrice } from "@/modules/plans/queries";

export const INVOICES_KEY = ["platform", "invoices"] as const;

export const STATUS_TONE: Record<InvoiceStatus, "warning" | "success" | "danger" | "neutral"> = {
  draft: "neutral",
  issued: "warning",
  paid: "success",
  overdue: "danger",
  void: "neutral",
};

const FILTERS: Array<{ value: InvoiceStatus | "all"; label: string }> = [
  { value: "all", label: "All" },
  { value: "draft", label: "Draft" },
  { value: "issued", label: "Issued" },
  { value: "overdue", label: "Overdue" },
  { value: "paid", label: "Paid" },
  { value: "void", label: "Void" },
];

const selectClass =
  "h-9 w-full rounded-md border border-input bg-transparent px-3 text-sm shadow-xs";

export function InvoicesPage() {
  const { permissions } = useAuth();
  const [filter, setFilter] = useState<InvoiceStatus | "all">("all");
  const [creating, setCreating] = useState(false);
  const query = useQuery({
    queryKey: [...INVOICES_KEY, filter],
    queryFn: () => listInvoices(filter === "all" ? {} : { status: filter }),
  });
  const canManage = can(permissions, "subscription.manage");

  return (
    <div className="space-y-6">
      <PageHeader
        title="Invoices"
        description="Invoices for plans, with their payments. Institution admins see issued invoices in their Billing page."
        actions={
          canManage ? <Button onClick={() => setCreating(true)}>New invoice</Button> : undefined
        }
      />
      <div className="flex flex-wrap gap-2" role="tablist" aria-label="Invoice status">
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
        <LoadingState label="Loading invoices…" rows={3} />
      ) : query.isError ? (
        <ErrorState error={query.error} onRetry={() => void query.refetch()} />
      ) : query.data.length === 0 ? (
        <EmptyState
          title="No invoices"
          description="Approving a plan request raises an invoice, or create one yourself."
        />
      ) : (
        <Card>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Number</TableHead>
                <TableHead>Institution</TableHead>
                <TableHead>Plan</TableHead>
                <TableHead className="text-right">Total</TableHead>
                <TableHead className="text-right">Due</TableHead>
                <TableHead>Due date</TableHead>
                <TableHead>Status</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {query.data.map((inv) => (
                <TableRow key={inv.id}>
                  <TableCell className="font-mono">
                    <Link className="underline" to={`/invoices/${inv.id}`}>
                      {inv.number ?? "Draft"}
                    </Link>
                  </TableCell>
                  <TableCell>{inv.organization_name ?? inv.organization_id.slice(0, 8)}</TableCell>
                  <TableCell>{inv.plan_name ?? "—"}</TableCell>
                  <TableCell className="text-right">
                    {formatPrice(inv.total_minor, inv.currency)}
                  </TableCell>
                  <TableCell className="text-right">
                    {formatPrice(inv.status === "void" ? 0 : inv.outstanding_minor, inv.currency)}
                  </TableCell>
                  <TableCell>{formatDate(inv.due_at)}</TableCell>
                  <TableCell>
                    <Badge tone={STATUS_TONE[inv.status]}>{inv.status}</Badge>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </Card>
      )}
      {creating ? <NewInvoiceDialog onClose={() => setCreating(false)} /> : null}
    </div>
  );
}

function NewInvoiceDialog({ onClose }: { onClose: () => void }) {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const orgs = useQuery({
    queryKey: ["platform", "organizations", "for-invoice"],
    queryFn: () => listOrganizations({ page_size: 100 }),
  });
  const plans = useQuery({
    queryKey: ["platform", "plans", "active"],
    queryFn: () => listPlans("active"),
  });
  const [orgId, setOrgId] = useState("");
  const [planId, setPlanId] = useState("");
  const [description, setDescription] = useState("");
  const [amount, setAmount] = useState("");
  const [issue, setIssue] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const run = useMutation({
    mutationFn: () => {
      const custom = description.trim() && amount.trim();
      return createInvoice({
        organization_id: orgId,
        plan_id: planId || null,
        lines: custom
          ? [
              {
                description: description.trim(),
                quantity: 1,
                unit_minor: Math.round(Number(amount) * 100),
              },
            ]
          : null,
        issue,
      });
    },
  });

  async function submit() {
    setError(null);
    if (!orgId) return setError("Choose the institution.");
    if (!planId && !(description.trim() && amount.trim())) {
      return setError("Choose a plan, or type a description and an amount.");
    }
    if (amount.trim() && !(Number(amount) >= 0)) return setError("The amount must be a number.");
    try {
      const created = await run.mutateAsync();
      void queryClient.invalidateQueries({ queryKey: INVOICES_KEY });
      onClose();
      void navigate(`/invoices/${created.id}`);
    } catch (err) {
      setError(describeError(err, {}) || "Could not create the invoice.");
    }
  }

  return (
    <Dialog open onOpenChange={(open) => (!open ? onClose() : undefined)}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>New invoice</DialogTitle>
          <DialogDescription>
            Based on a plan's price, or a line you type. Taxes from Billing settings are added. You
            can edit a draft before issuing it.
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-3">
          <div className="space-y-1.5">
            <Label htmlFor="inv-org">Institution</Label>
            <select
              id="inv-org"
              className={selectClass}
              value={orgId}
              onChange={(e) => setOrgId(e.target.value)}
            >
              <option value="">Choose…</option>
              {orgs.data?.items.map((o) => (
                <option key={o.id} value={o.id}>
                  {o.name}
                </option>
              ))}
            </select>
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="inv-plan">Plan (optional)</Label>
            <select
              id="inv-plan"
              className={selectClass}
              value={planId}
              onChange={(e) => setPlanId(e.target.value)}
            >
              <option value="">No plan, a custom line</option>
              {plans.data?.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name} ({formatPrice(p.price_minor, p.currency)})
                </option>
              ))}
            </select>
          </div>
          <div className="grid gap-3 sm:grid-cols-[1fr_8rem]">
            <div className="space-y-1.5">
              <Label htmlFor="inv-desc">Custom line (replaces the plan price)</Label>
              <Input
                id="inv-desc"
                value={description}
                maxLength={300}
                onChange={(e) => setDescription(e.target.value)}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="inv-amount">Amount</Label>
              <Input
                id="inv-amount"
                inputMode="decimal"
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
              />
            </div>
          </div>
          <label className="flex items-start gap-2 text-sm">
            <input
              type="checkbox"
              className="mt-1"
              checked={issue}
              onChange={(e) => setIssue(e.target.checked)}
            />
            <span>Issue it now (gives it a number and e-mails the institution admins)</span>
          </label>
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
            {run.isPending ? "Saving…" : issue ? "Create and issue" : "Create draft"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
