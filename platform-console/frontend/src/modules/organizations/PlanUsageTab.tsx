// "Plan & Usage" tab of an institution (Institution 360): read only. Plan and state, usage against
// each limit, what report-only mode would have refused, invoices, plan requests and reminders.
// Needs `subscription.view`; nothing here changes data (the Plan card on Overview does that).
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router";

import {
  getInstitutionOverview,
  type AttentionFlag,
  type InstitutionOverview,
  type LimitStatus,
} from "@/api/platform";
import { ErrorState, LoadingState } from "@/components/shared/States";
import { Badge, Card } from "@/components/ui/primitives";
import { formatDateTime } from "@/lib/format";
import { formatPrice } from "@/modules/plans/queries";
import { LifecycleBadge } from "@/modules/organizations/SubscriptionCard";

const ATTENTION_LABEL: Record<AttentionFlag, string> = {
  expiring_soon: "Expiring soon",
  in_grace: "In grace period",
  restricted: "Restricted",
  overdue_invoice: "Overdue invoice",
  open_request: "Open plan request",
  over_limit: "Over a limit",
  near_limit: "Near a limit",
};

export function attentionLabel(flag: AttentionFlag): string {
  return ATTENTION_LABEL[flag] ?? flag;
}

const LIMIT_TONE: Record<LimitStatus, "success" | "warning" | "danger" | "neutral"> = {
  unlimited: "neutral",
  ok: "success",
  near: "warning",
  at_limit: "warning",
  over: "danger",
};
const LIMIT_LABEL: Record<LimitStatus, string> = {
  unlimited: "No limit",
  ok: "OK",
  near: "Near the limit",
  at_limit: "At the limit",
  over: "Over the limit",
};
const BAR_COLOUR: Record<LimitStatus, string> = {
  unlimited: "bg-muted-foreground/40",
  ok: "bg-success",
  near: "bg-warning",
  at_limit: "bg-warning",
  over: "bg-danger",
};

const REMINDER_LABEL = (stage: string): string => {
  if (stage.startsWith("before_")) return `${stage.slice(7)} day(s) before the end`;
  if (stage.startsWith("grace_day_")) return `Grace period, day ${stage.slice(10)}`;
  if (stage === "expired") return "Plan ended";
  if (stage === "restricted") return "Restricted";
  return stage;
};

const REQUEST_LABEL: Record<string, string> = {
  pending: "Pending",
  awaiting_payment: "Awaiting payment",
  approved: "Approved",
  rejected: "Rejected",
  cancelled: "Cancelled",
};

function humanise(key: string): string {
  return key.replace(/[._]/g, " ").replace(/^./, (c) => c.toUpperCase());
}

function amount(used: number, unit: string): string {
  const shown = Number.isInteger(used) ? String(used) : used.toFixed(2);
  return unit && unit !== "count" ? `${shown} ${unit}` : shown;
}

export function PlanUsageTab({ orgId }: { orgId: string }) {
  const query = useQuery({
    queryKey: ["platform", "institution-overview", orgId],
    queryFn: () => getInstitutionOverview(orgId),
    staleTime: 30_000,
  });

  if (query.isPending) return <LoadingState label="Loading plan and usage" />;
  if (query.isError) {
    const code = (query.error as { code?: string }).code;
    if (code === "SUBSCRIPTION_NOT_FOUND") {
      return (
        <Card className="p-6 text-sm text-muted-foreground">
          This institution has no plan yet, so it has no limits and no usage to compare.
        </Card>
      );
    }
    return <ErrorState error={query.error} onRetry={() => void query.refetch()} />;
  }
  return <Body data={query.data} />;
}

function Body({ data }: { data: InstitutionOverview }) {
  const sub = data.subscription;
  return (
    <div className="space-y-6">
      <Card className="p-6 space-y-3">
        <div className="flex flex-wrap items-center gap-2">
          <h2 className="text-base font-semibold text-foreground">{sub.plan_name}</h2>
          <LifecycleBadge state={sub.state} />
          <Badge tone="neutral">
            {sub.enforcement_mode === "enforce" ? "Enforcing" : "Report only"}
          </Badge>
          {data.attention.map((flag) => (
            <Badge key={flag} tone="warning">
              {attentionLabel(flag)}
            </Badge>
          ))}
        </div>
        <dl className="grid gap-3 text-sm sm:grid-cols-3">
          <div>
            <dt className="text-muted-foreground">Term</dt>
            <dd>
              {formatDateTime(sub.term_start)} to{" "}
              {sub.term_end ? formatDateTime(sub.term_end) : "no end date"}
            </dd>
          </div>
          <div>
            <dt className="text-muted-foreground">Grace period ends</dt>
            <dd>{sub.grace_ends_at ? formatDateTime(sub.grace_ends_at) : "Not applicable"}</dd>
          </div>
          <div>
            <dt className="text-muted-foreground">Subscription status</dt>
            <dd className="capitalize">{sub.status}</dd>
          </div>
        </dl>
      </Card>

      <Card className="p-6 space-y-4">
        <h2 className="text-base font-semibold text-foreground">Usage against plan limits</h2>
        {!data.usage.available ? (
          <p className="text-sm text-muted-foreground">
            Usage could not be read from the institution&apos;s system just now. Try again in a
            moment.
          </p>
        ) : (
          <ul className="space-y-4">
            {data.usage.items.map((item) => (
              <li key={item.key} className="space-y-1.5">
                <div className="flex items-center justify-between gap-3 text-sm">
                  <span className="font-medium text-foreground">{item.name}</span>
                  <span className="flex items-center gap-2">
                    <span className="text-muted-foreground">
                      {amount(item.used, item.unit)} of{" "}
                      {item.value === null ? "unlimited" : amount(item.value, item.unit)}
                      {item.percent !== null ? ` (${item.percent}%)` : ""}
                    </span>
                    <Badge tone={LIMIT_TONE[item.status]}>{LIMIT_LABEL[item.status]}</Badge>
                  </span>
                </div>
                <div
                  className="h-2 overflow-hidden rounded-full bg-muted"
                  role="progressbar"
                  aria-label={item.name}
                  aria-valuemin={0}
                  aria-valuemax={100}
                  aria-valuenow={Math.min(item.percent ?? 0, 100)}
                >
                  <div
                    className={`h-full ${BAR_COLOUR[item.status]}`}
                    style={{ width: `${Math.min(item.percent ?? 0, 100)}%` }}
                  />
                </div>
              </li>
            ))}
          </ul>
        )}
        {data.usage.activity ? (
          <p className="border-t border-border pt-3 text-sm text-muted-foreground">
            {data.usage.activity.active_students} active students,{" "}
            {data.usage.activity.active_staff} active staff. Last staff sign-in:{" "}
            {data.usage.activity.last_staff_login_at
              ? formatDateTime(data.usage.activity.last_staff_login_at)
              : "never"}
            .
          </p>
        ) : null}
      </Card>

      <Card className="p-6 space-y-3">
        <h2 className="text-base font-semibold text-foreground">What enforcement would refuse</h2>
        {!data.shadow.available ? (
          <p className="text-sm text-muted-foreground">Not available just now.</p>
        ) : data.shadow.items.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            Nothing has been refused or flagged. Enforcement would change nothing for this
            institution today.
          </p>
        ) : (
          <>
            <p className="text-sm text-muted-foreground">
              {data.shadow.mode === "report_only"
                ? "In report-only mode nothing is blocked. These are the actions the plan would have refused."
                : "Actions the plan has refused."}
            </p>
            <ul className="divide-y divide-border text-sm">
              {data.shadow.items.map((s) => (
                <li key={s.key} className="flex items-center justify-between py-2">
                  <span>{humanise(s.key)}</span>
                  <span className="text-muted-foreground">
                    {s.count} time(s){s.last_at ? `, last ${formatDateTime(s.last_at)}` : ""}
                  </span>
                </li>
              ))}
            </ul>
          </>
        )}
      </Card>

      <Card className="p-6 space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-semibold text-foreground">Invoices</h2>
          <Link className="text-sm underline" to="/invoices">
            All invoices
          </Link>
        </div>
        <p className="text-sm text-muted-foreground">
          {data.invoices.open_count} open, {data.invoices.overdue_count} overdue.
          {data.invoices.outstanding.length
            ? ` Outstanding: ${data.invoices.outstanding.map((o) => formatPrice(o.minor, o.currency)).join(", ")}.`
            : ""}
          {data.invoices.last_paid_at
            ? ` Last paid ${formatDateTime(data.invoices.last_paid_at)}.`
            : ""}
        </p>
        {data.invoices.recent.length ? (
          <ul className="divide-y divide-border text-sm">
            {data.invoices.recent.map((inv) => (
              <li key={inv.id} className="flex items-center justify-between gap-3 py-2">
                <Link className="underline" to={`/invoices/${inv.id}`}>
                  {inv.number ?? "Draft"}
                </Link>
                <span className="text-muted-foreground">
                  {formatPrice(inv.total_minor, inv.currency)}
                </span>
                <Badge
                  tone={
                    inv.status === "paid"
                      ? "success"
                      : inv.status === "overdue"
                        ? "danger"
                        : "neutral"
                  }
                >
                  {inv.status}
                </Badge>
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-sm text-muted-foreground">No invoices yet.</p>
        )}
      </Card>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="p-6 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-foreground">Plan requests</h2>
            <Link className="text-sm underline" to="/plan-requests">
              Open requests
            </Link>
          </div>
          {data.requests.length ? (
            <ul className="divide-y divide-border text-sm">
              {data.requests.map((r) => (
                <li key={r.id} className="flex items-center justify-between gap-3 py-2">
                  <span>
                    {r.kind === "renew" ? "Renewal" : "Plan change"} to {r.plan_name ?? r.plan_code}
                  </span>
                  <Badge
                    tone={
                      r.status === "pending" || r.status === "awaiting_payment"
                        ? "warning"
                        : "neutral"
                    }
                  >
                    {REQUEST_LABEL[r.status] ?? r.status}
                  </Badge>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-muted-foreground">No requests yet.</p>
          )}
        </Card>

        <Card className="p-6 space-y-3">
          <h2 className="text-base font-semibold text-foreground">Reminders sent</h2>
          {data.reminders.length ? (
            <ul className="divide-y divide-border text-sm">
              {data.reminders.map((r) => (
                <li
                  key={`${r.term_end}-${r.stage}`}
                  className="flex items-center justify-between py-2"
                >
                  <span>{REMINDER_LABEL(r.stage)}</span>
                  <span className="text-muted-foreground">{formatDateTime(r.sent_at)}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-muted-foreground">No reminders sent yet.</p>
          )}
        </Card>
      </div>
    </div>
  );
}
