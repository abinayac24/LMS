// Billing settings (Phase 8a): everything printed on an invoice is configured here, with nothing
// fixed in code: free-form company / payment / footer lines (add whatever you need later), any number
// of taxes, the invoice prefix, days until due, the default currency, and whether approvals hold
// the plan until the invoice is paid. Saving replaces the lists; issued invoices keep their own copy.
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";

import { type BillingSettings, getBillingConfig, saveBillingConfig } from "@/api/platform";
import { useAuth } from "@/auth/AuthProvider";
import { can } from "@/auth/permissions";
import { useNotify } from "@/components/shared/Notifications";
import { PageHeader } from "@/components/shared/PageHeader";
import { describeError, ErrorState, LoadingState } from "@/components/shared/States";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card } from "@/components/ui/primitives";

import { PaymentGatewaySection } from "./PaymentGatewaySection";

const KEY = ["platform", "billing-config"] as const;
const SECTIONS = [
  { value: "company", label: "Company (top of the invoice)" },
  { value: "payment", label: "How to pay (bank details, UPI id, …)" },
  { value: "footer", label: "Footer" },
] as const;
const selectClass = "h-9 rounded-md border border-input bg-transparent px-2 text-sm shadow-xs";

export function BillingSettingsPage() {
  const { permissions } = useAuth();
  const notify = useNotify();
  const queryClient = useQueryClient();
  const canManage = can(permissions, "subscription.manage");
  const query = useQuery({ queryKey: KEY, queryFn: getBillingConfig });
  const [form, setForm] = useState<BillingSettings | null>(null);
  const [rates, setRates] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (query.data) {
      setForm(query.data);
      setRates(query.data.taxes.map((t) => (t.rate_bp / 100).toString()));
    }
  }, [query.data]);

  const save = useMutation({
    mutationFn: (input: BillingSettings) => saveBillingConfig(input),
    onSuccess: (saved) => {
      queryClient.setQueryData(KEY, saved);
      notify({ title: "Billing settings saved" });
    },
  });

  if (query.isPending || !form) return <LoadingState label="Loading settings…" rows={4} />;
  if (query.isError) return <ErrorState error={query.error} onRetry={() => void query.refetch()} />;

  const set = (patch: Partial<BillingSettings>) => setForm({ ...form, ...patch });

  async function submit() {
    setError(null);
    if (!form) return;
    const taxes = form.taxes.map((t, i) => ({ ...t, rate_bp: Math.round(Number(rates[i]) * 100) }));
    if (taxes.some((t) => !t.name.trim() || !(t.rate_bp >= 0 && t.rate_bp <= 100000))) {
      return setError("Each tax needs a name and a rate between 0 and 1000 percent.");
    }
    if (form.fields.some((f) => !f.label.trim() && !f.value.trim())) {
      return setError("Remove empty lines or fill them in.");
    }
    try {
      await save.mutateAsync({
        ...form,
        taxes,
        fields: form.fields.filter((f) => f.value.trim() || f.label.trim()),
      });
    } catch (err) {
      setError(describeError(err, {}) || "Could not save the settings.");
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Billing settings"
        description="What appears on invoices. Taxes are optional: add none if you do not charge tax. Issued invoices keep the details they were issued with."
        actions={
          canManage ? (
            <Button onClick={() => void submit()} disabled={save.isPending}>
              {save.isPending ? "Saving…" : "Save settings"}
            </Button>
          ) : undefined
        }
      />
      <fieldset disabled={!canManage} className="space-y-6">
        <Card className="grid gap-4 p-4 sm:grid-cols-4">
          <div className="space-y-1.5">
            <Label htmlFor="bs-prefix">Invoice prefix</Label>
            <Input
              id="bs-prefix"
              value={form.invoice_prefix}
              maxLength={10}
              onChange={(e) => set({ invoice_prefix: e.target.value.toUpperCase() })}
            />
            <p className="text-xs text-muted-foreground">
              Numbers look like {form.invoice_prefix || "INV"}-{new Date().getFullYear()}-0001 and
              restart each year.
            </p>
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="bs-due">Days until due</Label>
            <Input
              id="bs-due"
              inputMode="numeric"
              value={form.due_days}
              onChange={(e) =>
                set({ due_days: Math.max(0, Math.min(365, Number(e.target.value) || 0)) })
              }
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="bs-cur">Default currency</Label>
            <Input
              id="bs-cur"
              value={form.currency}
              maxLength={3}
              onChange={(e) => set({ currency: e.target.value.toUpperCase() })}
            />
            <p className="text-xs text-muted-foreground">
              Plan invoices use the plan&apos;s own currency.
            </p>
          </div>
          <label className="flex items-start gap-2 text-sm">
            <input
              type="checkbox"
              className="mt-1"
              checked={form.hold_default}
              onChange={(e) => set({ hold_default: e.target.checked })}
            />
            <span>
              Hold approved plan requests until the invoice is paid (can be changed per approval)
            </span>
          </label>
        </Card>

        <Card className="space-y-3 p-4">
          <h2 className="text-base font-semibold">Invoice lines</h2>
          {form.fields.map((f, i) => (
            <div key={i} className="grid gap-2 sm:grid-cols-[12rem_10rem_1fr_auto_auto]">
              <select
                aria-label="Section"
                className={selectClass}
                value={f.section}
                onChange={(e) =>
                  set({
                    fields: form.fields.map((x, j) =>
                      j === i ? { ...x, section: e.target.value as typeof f.section } : x,
                    ),
                  })
                }
              >
                {SECTIONS.map((s) => (
                  <option key={s.value} value={s.value}>
                    {s.label}
                  </option>
                ))}
              </select>
              <Input
                aria-label="Label"
                placeholder="Label (e.g. GSTIN)"
                value={f.label}
                maxLength={100}
                onChange={(e) =>
                  set({
                    fields: form.fields.map((x, j) =>
                      j === i ? { ...x, label: e.target.value } : x,
                    ),
                  })
                }
              />
              <Input
                aria-label="Value"
                placeholder="Value"
                value={f.value}
                maxLength={1000}
                onChange={(e) =>
                  set({
                    fields: form.fields.map((x, j) =>
                      j === i ? { ...x, value: e.target.value } : x,
                    ),
                  })
                }
              />
              <label className="flex items-center gap-1 text-xs">
                <input
                  type="checkbox"
                  checked={f.show_on_invoice}
                  onChange={(e) =>
                    set({
                      fields: form.fields.map((x, j) =>
                        j === i ? { ...x, show_on_invoice: e.target.checked } : x,
                      ),
                    })
                  }
                />
                Show
              </label>
              <Button
                size="sm"
                variant="outline"
                onClick={() => set({ fields: form.fields.filter((_, j) => j !== i) })}
              >
                Remove
              </Button>
            </div>
          ))}
          <Button
            size="sm"
            variant="outline"
            onClick={() =>
              set({
                fields: [
                  ...form.fields,
                  { section: "company", label: "", value: "", show_on_invoice: true },
                ],
              })
            }
          >
            Add line
          </Button>
          <p className="text-xs text-muted-foreground">
            The first company line is shown large (use the legal name). Add the address, tax id,
            bank details and anything else.
          </p>
        </Card>

        <Card className="space-y-3 p-4">
          <h2 className="text-base font-semibold">Taxes</h2>
          {form.taxes.length === 0 ? (
            <p className="text-sm text-muted-foreground">No tax is charged.</p>
          ) : null}
          {form.taxes.map((t, i) => (
            <div key={i} className="grid gap-2 sm:grid-cols-[1fr_8rem_auto_auto]">
              <Input
                aria-label="Tax name"
                placeholder="Name (e.g. GST)"
                value={t.name}
                maxLength={60}
                onChange={(e) =>
                  set({
                    taxes: form.taxes.map((x, j) => (j === i ? { ...x, name: e.target.value } : x)),
                  })
                }
              />
              <Input
                aria-label="Rate in percent"
                inputMode="decimal"
                placeholder="Rate %"
                value={rates[i] ?? ""}
                onChange={(e) => setRates(rates.map((r, j) => (j === i ? e.target.value : r)))}
              />
              <label className="flex items-center gap-1 text-xs">
                <input
                  type="checkbox"
                  checked={t.is_default}
                  onChange={(e) =>
                    set({
                      taxes: form.taxes.map((x, j) =>
                        j === i ? { ...x, is_default: e.target.checked } : x,
                      ),
                    })
                  }
                />
                Add to new invoices
              </label>
              <Button
                size="sm"
                variant="outline"
                onClick={() => {
                  set({ taxes: form.taxes.filter((_, j) => j !== i) });
                  setRates(rates.filter((_, j) => j !== i));
                }}
              >
                Remove
              </Button>
            </div>
          ))}
          <Button
            size="sm"
            variant="outline"
            onClick={() => {
              set({ taxes: [...form.taxes, { name: "", rate_bp: 0, is_default: true }] });
              setRates([...rates, "0"]);
            }}
          >
            Add tax
          </Button>
          <p className="text-xs text-muted-foreground">
            Prices are entered without tax; each tax is added on top of the subtotal.
          </p>
        </Card>
      </fieldset>
      {error ? (
        <p role="alert" className="text-sm text-danger">
          {error}
        </p>
      ) : null}
      <PaymentGatewaySection canManage={canManage} />
    </div>
  );
}
