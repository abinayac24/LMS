import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, Check } from "lucide-react";
import * as React from "react";
import { toast } from "sonner";
import { Breadcrumbs, PageHeader } from "@/components/app/Common";
import { ErrorState, InlineError } from "@/components/app/States";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from "@/components/ui/dialog";
import { Label, Textarea } from "@/components/ui/form-controls";
import { Skeleton } from "@/components/ui/skeleton";
import { api, errorMessage } from "@/lib/api";
import { P } from "@/lib/permissions";
import { formatDateTime } from "@/lib/utils";
import { Link } from "react-router-dom";
import { BuyPlanDialog } from "./payment/BuyPlanDialog";
import { PayInvoiceDialog, type PayableInvoice } from "./payment/PayInvoiceDialog";
import { PendingPayments } from "./payment/PendingPayments";
import { useAuth } from "@/stores/authStore";

type State = "active" | "grace" | "restricted";
interface Overview {
  serverTime: string;
  consoleAvailable: boolean;
  subscription: {
    planCode: string; planName: string; status: string; state: State;
    termEnd: string | null; graceSeconds: number | null; graceEndsAt: string | null;
  } | null;
  usage: { key: string; label: string; unit: string; used: number; limit: number | null }[];
  plans: PlanOffer[];
  pendingRequest: PlanRequest | null;
  requests: PlanRequest[];
}
interface PlanOffer {
  id: string; code: string; name: string; description: string; priceMinor: number; currency: string;
  termSeconds: number | null; exportWhenRestricted: boolean;
  features: { key: string; name: string; description: string; status: string }[];
  limits: { key: string; name: string; unit: string; value: number | null }[];
  exceeds: { key: string; label: string; used: number; limit: number }[];
  canRequest?: boolean;
  canBuyNow?: boolean;
}
interface PlanRequest {
  id: string; kind: "renew" | "change"; status: "pending" | "awaiting_payment" | "approved" | "rejected" | "cancelled";
  invoiceNumber?: string | null;
  invoiceId?: string | null;
  note: string | null; planId: string; planName: string; currentPlanName: string | null;
  requestedAt: string; decidedAt: string | null; decisionReason: string | null;
}

const KEY = ["/plan/overview"];
const STATE_LABEL: Record<State, string> = { active: "Active", grace: "Grace period", restricted: "Restricted" };
const STATE_VARIANT = { active: "success", grace: "warning", restricted: "danger" } as const;
const REQUEST_VARIANT = { pending: "warning", awaiting_payment: "warning", approved: "success", rejected: "danger", cancelled: "neutral" } as const;
const REQUEST_LABEL = { pending: "Waiting", awaiting_payment: "Awaiting payment", approved: "Approved", rejected: "Not approved", cancelled: "Cancelled" } as const;

function price(minor: number, currency: string) {
  if (minor === 0) return "Free";
  try { return new Intl.NumberFormat(undefined, { style: "currency", currency }).format(minor / 100); }
  catch { return `${(minor / 100).toFixed(2)} ${currency}`; }
}

function duration(seconds: number | null) {
  if (seconds === null) return "No end date";
  const units: [number, string][] = [[31_536_000, "year"], [2_592_000, "month"], [86_400, "day"], [3600, "hour"], [60, "minute"], [1, "second"]];
  for (const [size, name] of units) {
    if (seconds >= size && seconds % size === 0) { const n = seconds / size; return `${n} ${name}${n === 1 ? "" : "s"}`; }
  }
  return `${seconds} seconds`;
}

/** "3 days 4 h 12 min 05 s": a live countdown from the server clock, exact to the second. */
function countdown(ms: number) {
  const total = Math.max(0, Math.floor(ms / 1000));
  const d = Math.floor(total / 86400), h = Math.floor((total % 86400) / 3600), m = Math.floor((total % 3600) / 60), s = total % 60;
  const parts = [d ? `${d} d` : "", d || h ? `${h} h` : "", d || h || m ? `${m} min` : "", `${String(s).padStart(2, "0")} s`];
  return parts.filter(Boolean).join(" ");
}

function useServerNow(serverTime: string | undefined) {
  const offset = React.useMemo(() => (serverTime ? new Date(serverTime).getTime() - Date.now() : 0), [serverTime]);
  const [now, setNow] = React.useState(() => Date.now() + offset);
  React.useEffect(() => {
    setNow(Date.now() + offset);
    const id = window.setInterval(() => setNow(Date.now() + offset), 1000);
    return () => window.clearInterval(id);
  }, [offset]);
  return now;
}

/** My plan: the institution admin's view of the plan, live usage, the plans on offer and requests. */
export function MyPlanPage() {
  const qc = useQueryClient();
  const can = useAuth((s) => s.can);
  const canRequest = can(P.PLAN_REQUEST);
  const canBuy = can(P.PLAN_PURCHASE);
  const query = useQuery({
    queryKey: KEY,
    queryFn: async () => (await api.get<Overview>("/plan/overview")).data,
    refetchInterval: 30_000,
  });
  const data = query.data;
  // Opening My plan also re-reads the session's plan banner, so a stale one never outlives a visit here.
  React.useEffect(() => {
    void useAuth.getState().refreshEntitlements();
  }, []);
  const now = useServerNow(data?.serverTime);
  const [buying, setBuying] = React.useState<{ kind: "renew" | "change"; planId?: string } | null>(null);
  const [resumingInvoice, setResumingInvoice] = React.useState<PayableInvoice | null>(null);
  const [asking, setAsking] = React.useState<{ kind: "renew" | "change"; plan: PlanOffer | null } | null>(null);

  const cancel = useMutation({
    mutationFn: (id: string) => api.post(`/plan/requests/${id}/cancel`),
    onSuccess: () => { toast.success("Request cancelled"); void qc.invalidateQueries({ queryKey: KEY }); },
    onError: (e) => toast.error(errorMessage(e)),
  });

  if (query.isError) return <ErrorState error={query.error} onRetry={() => void query.refetch()} />;
  if (!data) return <div className="space-y-4"><Skeleton className="h-24" /><Skeleton className="h-48" /></div>;

  const sub = data.subscription;
  const termEnd = sub?.termEnd ? new Date(sub.termEnd).getTime() : null;
  const graceEnd = sub?.graceEndsAt ? new Date(sub.graceEndsAt).getTime() : null;
  const state: State = !sub ? "active" : sub.status !== "active" ? "restricted"
    : termEnd !== null && now >= termEnd ? (graceEnd !== null && now < graceEnd ? "grace" : "restricted") : "active";
  const current = data.plans.find((p) => p.code === sub?.planCode) ?? null;
  const pending = data.pendingRequest;

  return (
    <div className="space-y-6">
      <Breadcrumbs items={[{ label: "Institution" }, { label: "My plan" }]} />
      <PageHeader title="My plan" description="Your institution's plan, what you are using, and the plans you can move to. To renew or change a plan, send a request: the provider approves it and the plan is applied." />

      {!data.consoleAvailable && (
        <InlineError message="The plan list and requests are not available right now. Your plan and usage below are up to date. Try again in a few minutes." />
      )}

      {!sub ? (
        <Card><CardContent className="p-6 text-sm text-muted-foreground">Your institution has no plan assigned, so nothing is limited.</CardContent></Card>
      ) : (
        <Card>
          <CardHeader>
            <div className="flex flex-wrap items-center gap-3">
              <CardTitle className="text-xl">{sub.planName}</CardTitle>
              <Badge variant={STATE_VARIANT[state]}>{STATE_LABEL[state]}</Badge>
            </div>
            <CardDescription>
              {sub.status !== "active" ? "This plan is " + sub.status + ". Contact your provider."
                : termEnd === null ? "This plan has no end date."
                : state === "active" ? `Ends ${formatDateTime(sub.termEnd)}`
                : `Ended ${formatDateTime(sub.termEnd)}`}
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            {termEnd !== null && state === "active" && sub.status === "active" && (
              <p>Time left: <strong className="tabular-nums">{countdown(termEnd - now)}</strong></p>
            )}
            {state === "grace" && graceEnd !== null && (
              <p>Everything still works. Grace period ends in <strong className="tabular-nums">{countdown(graceEnd - now)}</strong> ({formatDateTime(sub.graceEndsAt)}). Renew before then to avoid restrictions.</p>
            )}
            {state === "restricted" && sub.status === "active" && (
              <p>The grace period is over. Some features are read-only or unavailable until the plan is renewed.</p>
            )}
            {canRequest && !pending && sub.status === "active" && termEnd !== null && (
              <div className="flex flex-wrap gap-2">
                {current?.canBuyNow && canBuy && (
                  <Button onClick={() => setBuying({ kind: "renew" })}>Renew now</Button>
                )}
                {current?.canRequest !== false && (
                  <Button variant={current?.canBuyNow && canBuy ? "outline" : "default"} onClick={() => setAsking({ kind: "renew", plan: current })}>Request renewal</Button>
                )}
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {pending && (
        <Card className="border-warning">
          <CardHeader>
            <CardTitle className="text-base">
              {pending.status === "awaiting_payment" ? "Approved, waiting for payment" : "Your request is waiting for approval"}
            </CardTitle>
            <CardDescription>
              {pending.kind === "renew" ? `Renew ${pending.planName}` : `Change to ${pending.planName}`} · sent {formatDateTime(pending.requestedAt)}
              {pending.status === "awaiting_payment"
                ? ` · the plan is applied once ${pending.invoiceNumber ? `invoice ${pending.invoiceNumber}` : "the invoice"} is paid. Withdrawing voids the invoice.`
                : ""}
            </CardDescription>
          </CardHeader>
          {canRequest && (
            <CardContent className="flex flex-wrap gap-2">
              {pending.status === "awaiting_payment" && pending.invoiceId && can(P.PLAN_PURCHASE) && (
                <Button asChild><Link to={`/app/billing/${pending.invoiceId}`}>Pay now</Link></Button>
              )}
              <Button variant="outline" disabled={cancel.isPending} onClick={() => cancel.mutate(pending.id)}>{pending.status === "awaiting_payment" ? "Withdraw request" : "Cancel request"}</Button>
            </CardContent>
          )}
        </Card>
      )}

      <Card>
        <CardHeader><CardTitle className="text-base">What you are using</CardTitle></CardHeader>
        <CardContent className="space-y-4">
          {data.usage.map((u) => {
            const pct = u.limit ? Math.min(100, (u.used / u.limit) * 100) : 0;
            const over = u.limit !== null && u.used > u.limit;
            return (
              <div key={u.key} className="space-y-1">
                <div className="flex justify-between text-sm">
                  <span className="capitalize">{u.label}</span>
                  <span className="tabular-nums text-muted-foreground">
                    {u.used}{u.unit ? ` ${u.unit}` : ""} of {u.limit === null ? "unlimited" : `${u.limit}${u.unit ? ` ${u.unit}` : ""}`}
                  </span>
                </div>
                {u.limit !== null && (
                  <div className="h-2 overflow-hidden rounded-full bg-secondary" role="progressbar" aria-valuenow={Math.round(pct)} aria-valuemin={0} aria-valuemax={100} aria-label={u.label}>
                    <div className={over ? "h-full bg-danger" : pct >= 90 ? "h-full bg-warning" : "h-full bg-primary"} style={{ width: `${pct}%` }} />
                  </div>
                )}
              </div>
            );
          })}
        </CardContent>
      </Card>

      {data.plans.length > 0 && (
        <section className="space-y-3">
          <h2 className="text-lg font-semibold">Plans you can choose</h2>
          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
            {data.plans.map((plan) => {
              const isCurrent = plan.code === sub?.planCode;
              return (
                <Card key={plan.id} className={isCurrent ? "border-primary" : undefined}>
                  <CardHeader>
                    <div className="flex items-center justify-between gap-2">
                      <CardTitle className="text-base">{plan.name}</CardTitle>
                      {isCurrent && <Badge variant="primary">Your plan</Badge>}
                    </div>
                    <CardDescription>{price(plan.priceMinor, plan.currency)} · {duration(plan.termSeconds)}</CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-3 text-sm">
                    {plan.description && <p className="text-muted-foreground">{plan.description}</p>}
                    <ul className="space-y-1">
                      {plan.limits.map((l) => (
                        <li key={l.key} className="flex justify-between"><span className="capitalize text-muted-foreground">{l.name}</span><span>{l.value === null ? "Unlimited" : `${l.value}${l.unit && l.unit !== "count" ? ` ${l.unit}` : ""}`}</span></li>
                      ))}
                    </ul>
                    <ul className="space-y-1">
                      {plan.features.map((f) => (
                        <li key={f.key} className="flex items-start gap-2"><Check className="mt-0.5 size-4 shrink-0 text-success" aria-hidden /><span>{f.name}{f.status === "coming_soon" ? " (coming soon)" : ""}</span></li>
                      ))}
                    </ul>
                    {!isCurrent && plan.exceeds.length > 0 && (
                      <p className="flex gap-2 rounded-md bg-warning-subtle p-2 text-xs text-warning-text">
                        <AlertTriangle className="size-4 shrink-0" aria-hidden />
                        You already use more than this plan allows ({plan.exceeds.map((e) => `${e.label}: ${e.used} of ${e.limit}`).join(", ")}). Your data stays, but you could not add more.
                      </p>
                    )}
                    {canBuy && plan.canBuyNow && !isCurrent && !pending && (
                      <Button className="w-full" onClick={() => setBuying({ kind: "change", planId: plan.id })}>Buy now</Button>
                    )}
                    {canRequest && plan.canRequest !== false && !isCurrent && !pending && (
                      <Button variant="outline" className="w-full" onClick={() => setAsking({ kind: "change", plan })}>
                        {current && plan.priceMinor !== current.priceMinor ? (plan.priceMinor > current.priceMinor ? "Request upgrade" : "Request downgrade") : "Request this plan"}
                      </Button>
                    )}
                  </CardContent>
                </Card>
              );
            })}
          </div>
        </section>
      )}

      {data.requests.length > 0 && (
        <Card>
          <CardHeader><CardTitle className="text-base">Your requests</CardTitle></CardHeader>
          <CardContent className="space-y-3 text-sm">
            {data.requests.map((r) => (
              <div key={r.id} className="flex flex-wrap items-start justify-between gap-2 border-b border-border pb-3 last:border-0 last:pb-0">
                <div>
                  <p className="font-medium">{r.kind === "renew" ? `Renew ${r.planName}` : `Change ${r.currentPlanName ?? "plan"} to ${r.planName}`}</p>
                  <p className="text-xs text-muted-foreground">Sent {formatDateTime(r.requestedAt)}{r.decidedAt ? ` · decided ${formatDateTime(r.decidedAt)}` : ""}</p>
                  {r.decisionReason && <p className="text-xs text-muted-foreground">Reason: {r.decisionReason}</p>}
                </div>
                <Badge variant={REQUEST_VARIANT[r.status]}>{REQUEST_LABEL[r.status]}</Badge>
              </div>
            ))}
          </CardContent>
        </Card>
      )}

      {canBuy && <PendingPayments onResumePurchase={(kind, planId) => setBuying({ kind, planId: kind === "renew" ? undefined : planId })} onResumeInvoice={setResumingInvoice} />}
      {resumingInvoice && <PayInvoiceDialog invoice={resumingInvoice} onClose={() => setResumingInvoice(null)} />}
      {buying && <BuyPlanDialog kind={buying.kind} planId={buying.planId} onClose={() => setBuying(null)} />}
      {asking && <RequestDialog kind={asking.kind} plan={asking.plan} onClose={() => setAsking(null)} onSent={() => void qc.invalidateQueries({ queryKey: KEY })} />}
    </div>
  );
}

function RequestDialog({ kind, plan, onClose, onSent }: { kind: "renew" | "change"; plan: PlanOffer | null; onClose: () => void; onSent: () => void }) {
  const [note, setNote] = React.useState("");
  const [error, setError] = React.useState<string | null>(null);
  const send = useMutation({
    mutationFn: () => api.post("/plan/requests", { kind, planId: kind === "change" ? plan?.id : undefined, note: note.trim() || undefined }),
    onSuccess: () => { toast.success("Request sent. You will be told by e-mail when it is decided."); onSent(); onClose(); },
    onError: (e) => setError(errorMessage(e)),
  });
  return (
    <Dialog open onOpenChange={(open) => (!open ? onClose() : undefined)}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{kind === "renew" ? "Request renewal" : `Request ${plan?.name ?? "plan"}`}</DialogTitle>
          <DialogDescription>
            {kind === "renew"
              ? "Ask the provider to renew your current plan for another term."
              : `Ask the provider to move your institution to the ${plan?.name} plan.`} The plan changes only after it is approved.
          </DialogDescription>
        </DialogHeader>
        {kind === "change" && plan && plan.exceeds.length > 0 && (
          <p className="flex gap-2 rounded-md bg-warning-subtle p-2 text-xs text-warning-text">
            <AlertTriangle className="size-4 shrink-0" aria-hidden />
            You already use more than this plan allows ({plan.exceeds.map((e) => `${e.label}: ${e.used} of ${e.limit}`).join(", ")}). Your data stays, but you could not add more.
          </p>
        )}
        <div className="space-y-1.5">
          <Label htmlFor="plan-note">Note for the provider (optional)</Label>
          <Textarea id="plan-note" value={note} maxLength={1000} onChange={(e) => setNote(e.target.value)} />
        </div>
        <InlineError message={error} />
        <DialogFooter>
          <Button variant="outline" onClick={onClose} disabled={send.isPending}>Close</Button>
          <Button onClick={() => { setError(null); send.mutate(); }} disabled={send.isPending}>{send.isPending ? "Sending…" : "Send request"}</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
