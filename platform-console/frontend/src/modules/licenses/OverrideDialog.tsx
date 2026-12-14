import { useQuery } from "@tanstack/react-query";
import { useState, type ReactNode } from "react";

import {
  getBillingConfig,
  getLicenseUsage,
  type LicenseDetail,
  type OverrideInput,
} from "@/api/platform";
import { formatAmount } from "@/components/shared/charts/LimitBars";
import { describeError } from "@/components/shared/States";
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
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Checkbox, NativeSelect, Textarea } from "@/components/ui/primitives";
import { cn } from "@/lib/utils";
import { LICENSES_KEY } from "@/modules/licenses/LicensesPage";

const ERRORS: Record<string, string> = {
  OVERRIDE_NOT_NEEDED:
    "That would add nothing: the limit is already unlimited, or the module is already in the plan, enabled or awaiting payment.",
  INVALID_BILLING: "Check the invoice details: price, start choice and payment term.",
  OVERRIDE_PAID_EXISTS: "A paid override for that module is already live or waiting for payment.",
  IDEMPOTENCY_KEY_REQUIRED: "Reload the page and try again.",
};

type Mode = "add" | "set" | "unlimited";
type Activation = "hold_until_paid" | "immediate";

const TERM_PRESETS = [7, 14, 30, 60];

function Choice({
  selected,
  onSelect,
  title,
  help,
  disabled,
}: {
  selected: boolean;
  onSelect: () => void;
  title: string;
  help: string;
  disabled?: boolean;
}) {
  return (
    <button
      type="button"
      role="radio"
      aria-checked={selected}
      disabled={disabled}
      onClick={onSelect}
      className={cn(
        "rounded-md border p-3 text-left text-sm transition-colors focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none disabled:cursor-not-allowed disabled:opacity-50",
        selected ? "border-primary bg-primary/5" : "border-border hover:bg-muted",
      )}
    >
      <span className="block font-semibold">{title}</span>
      <span className="mt-0.5 block text-xs text-muted-foreground">{help}</span>
    </button>
  );
}

function Step({ n, title, children }: { n: number; title: string; children: ReactNode }) {
  return (
    <section className="grid gap-3 rounded-lg border border-border p-4">
      <h3 className="flex items-center gap-2 text-sm font-semibold">
        <span className="flex size-5 items-center justify-center rounded-full bg-primary text-xs text-primary-foreground">
          {n}
        </span>
        {title}
      </h3>
      {children}
    </section>
  );
}

export function OverrideDialog({
  initialKey,
  lic,
  orgId,
  onClose,
  onSubmit,
}: {
  initialKey?: string;
  lic: LicenseDetail;
  orgId: string;
  onClose: () => void;
  onSubmit: (input: OverrideInput, idempotencyKey: string) => Promise<void>;
}) {
  const [kind, setKind] = useState<"limit" | "feature">("limit");
  const limitChoices = lic.limits;
  const moduleChoices = lic.modules.filter(
    (m) => !m.coming_soon && !(m.included && !m.by_override),
  );
  const [key, setKey] = useState(
    initialKey && limitChoices.some((l) => l.key === initialKey)
      ? initialKey
      : (limitChoices[0]?.key ?? ""),
  );
  const [mode, setMode] = useState<Mode>("add");
  const [value, setValue] = useState("");
  const [expires, setExpires] = useState("");
  const [reason, setReason] = useState("");
  const [charge, setCharge] = useState(false);
  const [amount, setAmount] = useState("");
  const [applyTax, setApplyTax] = useState(true);
  const [activation, setActivation] = useState<Activation>("hold_until_paid");
  const [dueDays, setDueDays] = useState<string | null>(null);
  const [description, setDescription] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  // Same query key as the page's usage charts, so this reuses the cached live numbers.
  const usage = useQuery({
    queryKey: [...LICENSES_KEY, orgId, "usage"],
    queryFn: () => getLicenseUsage(orgId),
  });
  const config = useQuery({
    queryKey: ["platform", "billing-config"],
    queryFn: getBillingConfig,
    retry: false,
  });
  const limit = kind === "limit" ? limitChoices.find((l) => l.key === key) : undefined;
  const used = usage.data?.available
    ? usage.data.items.find((i) => i.key === key)?.used
    : undefined;
  const unit = limit?.unit ?? "count";
  const thing = unit === "count" ? (limit?.name.toLowerCase() ?? "") : unit;
  const typed = value.trim() === "" ? null : Number(value);
  const typedOk = typed !== null && Number.isFinite(typed) && Number.isInteger(typed) && typed >= 0;
  // Billed adds are never replaced, so a later "set to" keeps them on top of its value; adds stack.
  const keptAdds = lic.overrides
    .filter(
      (o) =>
        o.kind === "limit" &&
        o.key === key &&
        o.mode === "add" &&
        o.status === "active" &&
        o.invoice_id,
    )
    .reduce((sum, o) => sum + (o.value ?? 0), 0);
  const billable = (kind === "limit" && mode === "add") || kind === "feature";
  const billed = billable && charge;
  let preview: number | "unlimited" | null = null;
  if (limit && mode === "unlimited") preview = "unlimited";
  else if (limit && typedOk) {
    if (mode === "set") preview = typed + keptAdds;
    else if (limit.value !== null) preview = limit.value + typed;
  }

  // ---- money
  const currency = config.data?.currency ?? "";
  const defaultTaxes = (config.data?.taxes ?? []).filter((t) => t.is_default);
  const amountMinor = amount.trim() === "" ? 0 : Math.round(Number(amount) * 100);
  const amountOk = Number.isFinite(amountMinor) && amountMinor >= 1;
  const taxLines = defaultTaxes.map((t) => ({
    name: t.name,
    rate: t.rate_bp / 100,
    minor: Math.round((amountOk ? amountMinor * t.rate_bp : 0) / 10000),
  }));
  const taxTotal = applyTax ? taxLines.reduce((s, t) => s + t.minor, 0) : 0;
  const money = (minor: number) => {
    const n = minor / 100;
    try {
      return currency
        ? new Intl.NumberFormat(undefined, { style: "currency", currency }).format(n)
        : n.toFixed(2);
    } catch {
      return `${n.toFixed(2)} ${currency}`;
    }
  };
  const termDefault = config.data && config.data.due_days >= 1 ? config.data.due_days : 14;
  const termText = dueDays ?? String(Math.min(termDefault, 365));
  const days = Number(termText);
  const daysOk = Number.isInteger(days) && days >= 1 && days <= 365;
  const dueOn = daysOk ? new Date(Date.now() + days * 86_400_000).toLocaleDateString() : null;

  function pickKind(next: "limit" | "feature") {
    setKind(next);
    setKey(next === "limit" ? (limitChoices[0]?.key ?? "") : (moduleChoices[0]?.key ?? ""));
  }
  async function submit() {
    const needsValue = kind === "limit" && mode !== "unlimited";
    const number = Number(value);
    if (!key) return setError("Choose what to override.");
    if (needsValue && (value.trim() === "" || !Number.isInteger(number) || number < 0)) {
      return setError("Enter a whole number of 0 or more.");
    }
    if (reason.trim().length < 5) return setError("Give a reason of at least 5 characters.");
    if (billed) {
      if (!amountOk) return setError("Enter a price greater than 0, or untick the charge.");
      if (!daysOk) return setError("The payment term is 1 to 365 days.");
    }
    setBusy(true);
    setError(null);
    try {
      await onSubmit(
        {
          kind,
          key,
          mode: kind === "feature" ? "enable" : mode,
          value: needsValue ? number : null,
          reason: reason.trim(),
          expires_at: expires ? new Date(expires).toISOString() : null,
          ...(billed
            ? {
                amount_minor: amountMinor,
                activation_mode: activation,
                due_days: days,
                apply_tax: applyTax,
                ...(description.trim() ? { description: description.trim() } : {}),
              }
            : {}),
        },
        crypto.randomUUID(),
      );
      onClose();
    } catch (err) {
      setError(describeError(err, ERRORS) || "Could not save that.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Dialog open onOpenChange={(o) => (!o ? onClose() : undefined)}>
      <DialogContent className="max-w-2xl">
        <DialogHeader>
          <DialogTitle>Add an override</DialogTitle>
          <DialogDescription>
            Changes this license only, not its plan. Extra limits stack on top of each other.
          </DialogDescription>
        </DialogHeader>

        <Step n={1} title="What do you want to change?">
          <div role="radiogroup" aria-label="Override type" className="grid gap-2 sm:grid-cols-2">
            <Choice
              selected={kind === "limit"}
              onSelect={() => pickKind("limit")}
              title="A limit"
              help="Campuses, students, staff, storage and so on"
            />
            <Choice
              selected={kind === "feature"}
              onSelect={() => pickKind("feature")}
              disabled={moduleChoices.length === 0}
              title="An add-on module"
              help={
                moduleChoices.length === 0
                  ? "None available: every releasable module is already in this plan"
                  : "Switch on a module the plan does not include"
              }
            />
          </div>
          <div>
            <Label htmlFor="ov-key">{kind === "limit" ? "Which limit" : "Which module"}</Label>
            <NativeSelect id="ov-key" value={key} onChange={(e) => setKey(e.target.value)}>
              {(kind === "limit" ? limitChoices : moduleChoices).map((c) => (
                <option key={c.key} value={c.key}>
                  {c.name}
                </option>
              ))}
            </NativeSelect>
            {limit ? (
              <p className="mt-1 text-xs text-muted-foreground" data-testid="ov-current">
                Plan limit:{" "}
                {limit.plan_value === null ? "Unlimited" : formatAmount(limit.plan_value, unit)}
                {limit.overridden
                  ? ` | Current effective limit: ${limit.value === null ? "Unlimited" : formatAmount(limit.value, unit)}`
                  : ""}
                {" | In use: "}
                {used === undefined
                  ? usage.isPending
                    ? "loading..."
                    : "unavailable"
                  : formatAmount(used, unit)}
              </p>
            ) : null}
          </div>

          {kind === "limit" ? (
            <>
              <div
                role="radiogroup"
                aria-label="How to change"
                className="grid gap-2 sm:grid-cols-3"
              >
                <Choice
                  selected={mode === "add"}
                  onSelect={() => setMode("add")}
                  title="Give extra"
                  help="On top of the plan's limit"
                />
                <Choice
                  selected={mode === "set"}
                  onSelect={() => setMode("set")}
                  title="Set a new limit"
                  help="Replace the plan's value"
                />
                <Choice
                  selected={mode === "unlimited"}
                  onSelect={() => setMode("unlimited")}
                  title="Unlimited"
                  help="Remove the cap"
                />
              </div>
              {mode !== "unlimited" ? (
                <div>
                  <Label htmlFor="ov-value">
                    {mode === "add" ? "Extra limit to give" : "New limit"} (required)
                  </Label>
                  <div className="flex flex-wrap items-center gap-2">
                    {mode === "add" ? (
                      <span
                        className="text-lg font-semibold text-muted-foreground"
                        aria-hidden="true"
                      >
                        +
                      </span>
                    ) : null}
                    <Input
                      id="ov-value"
                      type="number"
                      min={0}
                      step={1}
                      inputMode="numeric"
                      autoFocus
                      className="max-w-36 text-base font-semibold"
                      placeholder={mode === "add" ? "e.g. 5" : "e.g. 750"}
                      value={value}
                      onChange={(e) => setValue(e.target.value)}
                    />
                    <span className="text-sm text-muted-foreground">{thing}</span>
                    {mode === "add" ? (
                      <span className="ml-2 flex flex-wrap items-center gap-1.5">
                        {[1, 5, 10, 50, 100].map((n) => (
                          <button
                            key={n}
                            type="button"
                            className="rounded-full border border-border px-2.5 py-0.5 text-xs hover:bg-muted"
                            onClick={() => setValue(String(n))}
                          >
                            +{n}
                          </button>
                        ))}
                      </span>
                    ) : null}
                  </div>
                </div>
              ) : null}
              {limit && mode === "add" && limit.plan_value === null ? (
                <p className="text-xs text-warning">
                  The plan already has no limit here, so there is nothing to add.
                </p>
              ) : null}
              {preview !== null ? (
                <p
                  className="rounded-md bg-muted px-3 py-2 text-sm font-medium"
                  aria-live="polite"
                  data-testid="ov-preview"
                >
                  {billed && activation === "hold_until_paid"
                    ? "New limit after payment:"
                    : "New limit:"}{" "}
                  {preview === "unlimited" ? "Unlimited" : formatAmount(preview, unit)}
                  {unit === "count" && preview !== "unlimited" && limit ? ` ${thing}` : ""}
                  {preview !== "unlimited" && used !== undefined && preview < used ? (
                    <span className="mt-1 block font-normal text-warning">
                      Below current usage ({formatAmount(used, unit)}): new additions stay blocked
                      until usage drops.
                    </span>
                  ) : null}
                </p>
              ) : null}
            </>
          ) : null}
        </Step>

        <Step n={2} title="How long?">
          <div>
            <Label htmlFor="ov-expires">Ends on (optional)</Label>
            <Input
              id="ov-expires"
              type="datetime-local"
              className="max-w-64"
              value={expires}
              onChange={(e) => setExpires(e.target.value)}
            />
            <p className="mt-1 text-xs text-muted-foreground">Leave empty for no end date.</p>
          </div>
        </Step>

        <Step n={3} title="Billing">
          {!billable ? (
            <p className="text-sm text-muted-foreground">
              Only extra limits and add-on modules can be charged. This change is free.
            </p>
          ) : (
            <div className="grid gap-3" data-testid="ov-billing">
              <label className="flex items-start gap-2 text-sm">
                <Checkbox
                  checked={charge}
                  onChange={(e) => setCharge(e.target.checked)}
                  className="mt-0.5"
                />
                <span>
                  <span className="font-medium">Charge the institution for this</span>
                  <span className="block text-xs text-muted-foreground">
                    Issues an invoice with this override. Leave unticked for a free override.
                  </span>
                </span>
              </label>
              {charge ? (
                <>
                  <div>
                    <Label htmlFor="ov-amount">Price before tax</Label>
                    <div className="flex items-center gap-2">
                      {currency ? (
                        <span className="text-sm text-muted-foreground">{currency}</span>
                      ) : null}
                      <Input
                        id="ov-amount"
                        type="number"
                        min={0}
                        step="0.01"
                        inputMode="decimal"
                        className="max-w-48"
                        placeholder="e.g. 500.00"
                        value={amount}
                        onChange={(e) => setAmount(e.target.value)}
                      />
                    </div>
                  </div>
                  <div className="grid gap-2">
                    <label className="flex items-start gap-2 text-sm">
                      <Checkbox
                        checked={applyTax}
                        onChange={(e) => setApplyTax(e.target.checked)}
                        className="mt-0.5"
                      />
                      <span>
                        <span className="font-medium">Add tax to the invoice</span>
                        <span className="block text-xs text-muted-foreground">
                          {defaultTaxes.length > 0
                            ? `Uses the default taxes from Billing settings (${defaultTaxes.map((t) => `${t.name} ${t.rate_bp / 100}%`).join(", ")}). Untick to invoice the price as it is.`
                            : "No default tax is set in Billing settings, so nothing would be added."}
                        </span>
                      </span>
                    </label>
                    {amountOk ? (
                      <dl
                        className="grid grid-cols-[1fr_auto] gap-x-6 gap-y-1 rounded-md bg-muted px-3 py-2 text-sm"
                        data-testid="ov-total"
                      >
                        <dt className="text-muted-foreground">Price</dt>
                        <dd className="text-right">{money(amountMinor)}</dd>
                        {applyTax
                          ? taxLines.map((t) => (
                              <div key={t.name} className="contents">
                                <dt className="text-muted-foreground">
                                  {t.name} ({t.rate}%)
                                </dt>
                                <dd className="text-right">{money(t.minor)}</dd>
                              </div>
                            ))
                          : null}
                        <dt className="font-semibold">Invoice total</dt>
                        <dd className="text-right font-semibold">
                          {money(amountMinor + taxTotal)}
                        </dd>
                      </dl>
                    ) : null}
                  </div>

                  <div>
                    <p className="mb-1 text-sm font-medium">When does it start?</p>
                    <div
                      role="radiogroup"
                      aria-label="When does it start"
                      className="grid gap-2 sm:grid-cols-2"
                    >
                      <Choice
                        selected={activation === "hold_until_paid"}
                        onSelect={() => setActivation("hold_until_paid")}
                        title="After payment"
                        help="Nothing changes until the invoice is paid, online or recorded by hand. It then switches on by itself."
                      />
                      <Choice
                        selected={activation === "immediate"}
                        onSelect={() => setActivation("immediate")}
                        title="Right now"
                        help="Starts at once. If the invoice is unpaid at its due date the extra is removed. Records already added stay; only new additions are blocked."
                      />
                    </div>
                  </div>

                  <div>
                    <Label htmlFor="ov-due">Payment term</Label>
                    <div className="flex flex-wrap items-center gap-2">
                      <Input
                        id="ov-due"
                        type="number"
                        min={1}
                        max={365}
                        step={1}
                        className="max-w-24"
                        value={termText}
                        onChange={(e) => setDueDays(e.target.value)}
                      />
                      <span className="text-sm text-muted-foreground">days</span>
                      {TERM_PRESETS.map((n) => (
                        <button
                          key={n}
                          type="button"
                          aria-pressed={days === n}
                          className={cn(
                            "rounded-full border px-2.5 py-0.5 text-xs hover:bg-muted",
                            days === n ? "border-primary bg-primary/5" : "border-border",
                          )}
                          onClick={() => setDueDays(String(n))}
                        >
                          {n}
                        </button>
                      ))}
                    </div>
                    <p className="mt-1 text-xs text-muted-foreground">
                      {dueOn
                        ? `The institution must pay by ${dueOn}. Choose 1 to 365 days.`
                        : "Enter 1 to 365 days."}
                    </p>
                  </div>

                  <div>
                    <Label htmlFor="ov-desc">Invoice line (optional)</Label>
                    <Input
                      id="ov-desc"
                      maxLength={200}
                      placeholder="Default text is generated"
                      value={description}
                      onChange={(e) => setDescription(e.target.value)}
                    />
                  </div>
                </>
              ) : null}
            </div>
          )}
        </Step>

        <Step n={4} title="Why?">
          <div>
            <Label htmlFor="ov-reason">Reason (kept in the history)</Label>
            <Textarea
              id="ov-reason"
              value={reason}
              maxLength={500}
              onChange={(e) => setReason(e.target.value)}
            />
          </div>
        </Step>

        {error ? <Alert role="alert">{error}</Alert> : null}
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>
            Cancel
          </Button>
          <Button disabled={busy} onClick={() => void submit()}>
            {billed ? "Save and issue invoice" : "Save override"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
