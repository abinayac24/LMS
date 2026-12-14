// Online payment (Razorpay) settings (Phase 8b-3). Keys are typed here and never shown again: the
// server stores the secrets encrypted and only tells us whether one is set. Payments stay OFF until
// everything is filled in and the switch is turned on; "Test connection" asks Razorpay one harmless
// question with the SAVED keys.
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";

import {
  getPaymentGateway,
  type PaymentGatewaySettings,
  savePaymentGateway,
  testPaymentGateway,
} from "@/api/platform";
import { useNotify } from "@/components/shared/Notifications";
import { describeError, ErrorState, LoadingState } from "@/components/shared/States";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card } from "@/components/ui/primitives";

const KEY = ["platform", "payment-gateway"] as const;
const selectClass = "h-9 rounded-md border border-input bg-transparent px-2 text-sm shadow-xs";

export function PaymentGatewaySection({ canManage }: { canManage: boolean }) {
  const notify = useNotify();
  const queryClient = useQueryClient();
  const query = useQuery({ queryKey: KEY, queryFn: getPaymentGateway });
  const [mode, setMode] = useState<"test" | "live">("test");
  const [enabled, setEnabled] = useState(false);
  const [keyId, setKeyId] = useState("");
  const [keySecret, setKeySecret] = useState("");
  const [webhookSecret, setWebhookSecret] = useState("");
  const [currencies, setCurrencies] = useState("");
  const [blockOverdue, setBlockOverdue] = useState(true);
  const [error, setError] = useState<string | null>(null);

  function load(s: PaymentGatewaySettings) {
    setMode(s.mode);
    setEnabled(s.enabled);
    setKeyId(s.key_id ?? "");
    setCurrencies(s.currencies.join(", "));
    setBlockOverdue(s.block_when_overdue);
    setKeySecret("");
    setWebhookSecret("");
  }

  useEffect(() => {
    if (query.data) load(query.data);
  }, [query.data]);

  const save = useMutation({
    mutationFn: savePaymentGateway,
    onSuccess: (saved) => {
      queryClient.setQueryData(KEY, saved);
      load(saved);
      notify({ title: "Payment settings saved" });
    },
  });
  const test = useMutation({
    mutationFn: testPaymentGateway,
    onSuccess: () => notify({ title: "Connected to Razorpay" }),
  });

  if (query.isPending) return <LoadingState label="Loading payment settings…" rows={3} />;
  if (query.isError) return <ErrorState error={query.error} onRetry={() => void query.refetch()} />;
  const stored = query.data;

  async function submit() {
    setError(null);
    try {
      await save.mutateAsync({
        mode,
        enabled,
        key_id: keyId.trim() || null,
        key_secret: keySecret.trim() || null,
        webhook_secret: webhookSecret.trim() || null,
        currencies: currencies
          .split(/[\s,]+/)
          .map((c) => c.trim().toUpperCase())
          .filter(Boolean),
        block_when_overdue: blockOverdue,
      });
    } catch (err) {
      setError(describeError(err, {}) || "Could not save the payment settings.");
    }
  }

  async function runTest() {
    setError(null);
    try {
      await test.mutateAsync();
    } catch (err) {
      setError(describeError(err, {}) || "Could not reach Razorpay with the saved keys.");
    }
  }

  const webhookUrl = `${window.location.origin}/api/v1/webhooks/razorpay`;

  return (
    <Card className="space-y-4 p-4" data-testid="payment-gateway">
      <div>
        <h2 className="text-base font-semibold">Online payment (Razorpay)</h2>
        <p className="text-sm text-muted-foreground">
          Institutions pay invoices by card, UPI, net banking or wallet in Razorpay&apos;s own
          window. Card details never reach this system. Money goes to your Razorpay account.
        </p>
      </div>
      {!stored.encryption_available ? (
        <p role="alert" className="text-sm text-danger">
          The encryption key is not set on the server, so secrets cannot be stored yet.
        </p>
      ) : null}
      <fieldset disabled={!canManage} className="space-y-4">
        <div className="grid gap-4 sm:grid-cols-3">
          <div className="space-y-1.5">
            <Label htmlFor="pg-mode">Mode</Label>
            <select
              id="pg-mode"
              className={selectClass}
              value={mode}
              onChange={(e) => setMode(e.target.value as "test" | "live")}
            >
              <option value="test">Test (no real money)</option>
              <option value="live">Live (real money)</option>
            </select>
          </div>
          <div className="space-y-1.5 sm:col-span-2">
            <Label htmlFor="pg-key">Key id</Label>
            <Input
              id="pg-key"
              value={keyId}
              placeholder={mode === "test" ? "rzp_test_…" : "rzp_live_…"}
              autoComplete="off"
              onChange={(e) => setKeyId(e.target.value)}
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="pg-secret">Key secret</Label>
            <Input
              id="pg-secret"
              type="password"
              autoComplete="new-password"
              value={keySecret}
              placeholder={stored.key_secret_set ? "Saved — leave blank to keep" : "Not set"}
              onChange={(e) => setKeySecret(e.target.value)}
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="pg-hook">Webhook secret</Label>
            <Input
              id="pg-hook"
              type="password"
              autoComplete="new-password"
              value={webhookSecret}
              placeholder={stored.webhook_secret_set ? "Saved — leave blank to keep" : "Not set"}
              onChange={(e) => setWebhookSecret(e.target.value)}
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="pg-cur">Currencies accepted</Label>
            <Input
              id="pg-cur"
              value={currencies}
              placeholder="INR, USD"
              onChange={(e) => setCurrencies(e.target.value)}
            />
          </div>
        </div>
        <div className="space-y-1 text-sm">
          <p>
            Webhook address to enter in the Razorpay dashboard (events: payment.captured,
            payment.failed, order.paid, refund.created):
          </p>
          <code className="block break-all rounded-md bg-muted px-2 py-1 text-xs">
            {webhookUrl}
          </code>
          <p className="text-xs text-muted-foreground">
            Razorpay must be able to reach this address from the internet. Without the webhook a
            payment is still confirmed when the payer returns, but not if they close the window.
          </p>
        </div>
        <label className="flex items-start gap-2 text-sm">
          <input
            type="checkbox"
            className="mt-1"
            checked={blockOverdue}
            onChange={(e) => setBlockOverdue(e.target.checked)}
          />
          <span>Block buying a plan online while an invoice is overdue</span>
        </label>
        <label className="flex items-start gap-2 text-sm font-medium">
          <input
            type="checkbox"
            className="mt-1"
            checked={enabled}
            onChange={(e) => setEnabled(e.target.checked)}
          />
          <span>Online payments are ON</span>
        </label>
      </fieldset>
      {error ? (
        <p role="alert" className="text-sm text-danger">
          {error}
        </p>
      ) : null}
      {canManage ? (
        <div className="flex flex-wrap gap-2">
          <Button onClick={() => void submit()} disabled={save.isPending}>
            {save.isPending ? "Saving…" : "Save payment settings"}
          </Button>
          <Button
            variant="outline"
            onClick={() => void runTest()}
            disabled={test.isPending || !stored.key_secret_set}
          >
            {test.isPending ? "Testing…" : "Test connection (saved keys)"}
          </Button>
        </div>
      ) : null}
    </Card>
  );
}
