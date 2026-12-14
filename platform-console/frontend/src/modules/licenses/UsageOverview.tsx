// "Plan limits and live usage" for one license, built to be understood at a glance:
//   1. a one-line health verdict (everything fine / N resources close to the limit / N over),
//   2. one card per resource with a ring gauge (one colour per resource), the number used, what is left and a plain-words status,
//   (Modules are shown once, in the page's own "Modules" table below.)
// Drawn with SVG and design tokens only (no chart library: ADR-0014). Colour is never the only
// signal: every card also prints a word ("Healthy", "Almost full", "Over the limit") and the numbers.
import {
  BookOpen,
  Building2,
  CircleAlert,
  CircleCheck,
  GraduationCap,
  HardDrive,
  Infinity as InfinityIcon,
  Plus,
  TriangleAlert,
  Upload,
  Users,
  type LucideIcon,
} from "lucide-react";
import { useId } from "react";

import type { LicenseUsage, LicenseUsageItem, LimitStatus } from "@/api/platform";
import { formatAmount } from "@/components/shared/charts/LimitBars";
import { Badge, Card } from "@/components/ui/primitives";
import { formatDateTime } from "@/lib/format";

const ICON: Record<string, LucideIcon> = {
  max_campuses: Building2,
  max_students: GraduationCap,
  max_staff: Users,
  max_courses: BookOpen,
  storage_gb: HardDrive,
  max_upload_mb: Upload,
};

// A card that is near its limit, full or over uses these state colours (yellow-to-orange, red);
// a healthy or unlimited card uses its own resource colour (below). Words are printed as well.
interface Look {
  from: string;
  to: string;
  text: string;
  edge: string;
}
const LOOK: Record<LimitStatus, Look> = {
  unlimited: { from: "var(--info)", to: "var(--info)", text: "text-info", edge: "" },
  ok: { from: "var(--success)", to: "var(--info)", text: "text-info", edge: "" },
  near: { from: "var(--warning)", to: "var(--chart-2)", text: "text-chart-2", edge: "" },
  at_limit: {
    from: "var(--danger)",
    to: "var(--danger)",
    text: "text-danger",
    edge: "border-danger/40",
  },
  over: {
    from: "var(--danger)",
    to: "var(--danger)",
    text: "text-danger",
    edge: "border-danger/40",
  },
};

// One colour per resource (theme chart tokens), used while the card is healthy AND while the
// resource has no limit, so an unlimited card keeps its own colour. Near the limit, full and over
// always switch to the state colours above. The key is the limit key the API returns.
function resourceLook(key: string, token: string, text: string): [string, Look] {
  return [key, { from: `var(${token})`, to: `var(${token})`, text, edge: "" }];
}
const RESOURCE_LOOK: Record<string, Look> = Object.fromEntries([
  resourceLook("max_campuses", "--chart-1", "text-chart-1"),
  resourceLook("max_students", "--chart-4", "text-chart-4"),
  resourceLook("max_staff", "--chart-3", "text-chart-3"),
  resourceLook("max_courses", "--chart-5", "text-chart-5"),
  resourceLook("storage_gb", "--chart-6", "text-chart-6"),
]);

function lookFor(item: LicenseUsageItem): Look {
  if (item.status === "ok" || item.status === "unlimited") {
    return RESOURCE_LOOK[item.key] ?? LOOK[item.status];
  }
  return LOOK[item.status];
}

function pillFor(item: LicenseUsageItem): { label: string; cls: string } | null {
  switch (item.status) {
    case "ok":
      return null;
    case "near":
      return { label: `Near limit ${item.percent ?? 0}%`, cls: "bg-warning/20 text-chart-2" };
    case "at_limit":
      return { label: "Limit reached", cls: "bg-danger/15 text-danger" };
    case "over":
      return { label: "Over the limit", cls: "bg-danger/15 text-danger" };
    default:
      return { label: "No limit", cls: "bg-info/15 text-info" };
  }
}

// A ring gauge: the gradient arc is what is used, the grey track what is left; the percentage and
// "used/limit" sit in the middle. An unlimited resource shows a soft full ring and an infinity sign.
function Ring({ item, look }: { item: LicenseUsageItem; look: Look }) {
  const gid = useId();
  const unlimited = item.value === null;
  const pct = unlimited ? 100 : Math.min(Math.max(item.percent ?? 0, 0), 100);
  const r = 42;
  const c = 2 * Math.PI * r;
  return (
    <div className="relative size-32 shrink-0">
      <svg viewBox="0 0 100 100" className="size-32 -rotate-90" aria-hidden="true">
        <defs>
          <linearGradient id={gid} gradientUnits="userSpaceOnUse" x1="92" y1="50" x2="8" y2="50">
            <stop offset="0" stopColor={look.from} />
            <stop offset="1" stopColor={look.to} />
          </linearGradient>
        </defs>
        <circle cx="50" cy="50" r={r} fill="none" strokeWidth="8" className="stroke-border" />
        {pct > 0 ? (
          <circle
            cx="50"
            cy="50"
            r={r}
            fill="none"
            strokeWidth="8"
            strokeLinecap={pct >= 100 ? "butt" : "round"}
            strokeDasharray={`${(pct / 100) * c} ${c}`}
            stroke={`url(#${gid})`}
            opacity={unlimited ? 0.35 : 1}
          />
        ) : null}
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        {unlimited ? (
          <InfinityIcon className={`size-9 ${look.text}`} aria-hidden="true" />
        ) : (
          <>
            <span className={`text-3xl font-bold tabular-nums leading-none ${look.text}`}>
              {item.percent ?? 0}%
            </span>
            <span className="mt-1.5 text-xs text-muted-foreground">
              {formatAmount(item.used, item.unit)}/{formatAmount(item.value ?? 0, item.unit)}
            </span>
          </>
        )}
      </div>
    </div>
  );
}

function ResourceCard({
  item,
  onOverride,
}: {
  item: LicenseUsageItem;
  onOverride?: (key: string) => void;
}) {
  const Icon = ICON[item.key] ?? Building2;
  const look = lookFor(item);
  const unlimited = item.value === null;
  const left = unlimited ? null : Math.max((item.value ?? 0) - item.used, 0);
  const overridden = item.value !== item.plan_value;
  const pill = pillFor(item);
  return (
    <Card className={`space-y-3 p-5 ${look.edge}`} data-testid={`usage-${item.key}`}>
      <div className="flex items-center justify-between gap-2">
        <div className="flex min-w-0 items-center gap-2.5">
          <Icon
            className={`size-5 shrink-0 ${item.status === "ok" || item.status === "unlimited" ? look.text : "text-muted-foreground"}`}
            aria-hidden="true"
          />
          <span className="truncate text-base font-semibold">{item.name}</span>
        </div>
        {onOverride ? (
          <button
            type="button"
            className="inline-flex shrink-0 items-center gap-1 text-sm font-medium text-info hover:underline"
            onClick={() => onOverride(item.key)}
            aria-label={`Add an override for ${item.name}`}
          >
            <Plus className="size-4" aria-hidden="true" />
            Override
          </button>
        ) : null}
      </div>
      <div className="flex items-center gap-5">
        <Ring item={item} look={look} />
        <div className="min-w-0 space-y-1">
          <p className="text-3xl font-bold tabular-nums leading-tight">
            {formatAmount(item.used, item.unit)}
          </p>
          <p className="text-sm text-muted-foreground">
            {unlimited
              ? "in use, no limit"
              : `of ${formatAmount(item.value ?? 0, item.unit)} limit`}
          </p>
          <p className="text-xs text-muted-foreground/80">
            {unlimited
              ? "Your plan has no cap on this."
              : item.status === "over"
                ? `${formatAmount(item.used - (item.value ?? 0), item.unit)} over, new additions blocked`
                : item.status === "at_limit"
                  ? "Full, new additions blocked"
                  : `${formatAmount(left ?? 0, item.unit)} remaining`}
          </p>
          <div className="flex flex-wrap items-center gap-1.5 pt-1">
            {pill ? (
              <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${pill.cls}`}>
                {pill.label}
              </span>
            ) : null}
            {overridden ? (
              <Badge tone="info">
                Override: plan{" "}
                {item.plan_value === null ? "unlimited" : formatAmount(item.plan_value, item.unit)}
              </Badge>
            ) : null}
          </div>
        </div>
      </div>
    </Card>
  );
}

function Verdict({ items }: { items: readonly LicenseUsageItem[] }) {
  const over = items.filter((i) => i.status === "over" || i.status === "at_limit");
  const near = items.filter((i) => i.status === "near");
  if (over.length > 0) {
    return (
      <div className="flex items-start gap-3 rounded-lg border border-danger/40 bg-danger/10 p-3 text-sm">
        <CircleAlert className="mt-0.5 size-5 shrink-0 text-danger" aria-hidden="true" />
        <p>
          <strong>Action needed.</strong> {over.map((i) => i.name).join(", ")}{" "}
          {over.length === 1 ? "has" : "have"} reached the limit, so new additions are blocked. Add
          an override or move the organization to a bigger plan.
        </p>
      </div>
    );
  }
  if (near.length > 0) {
    return (
      <div className="flex items-start gap-3 rounded-lg border border-warning/40 bg-warning/10 p-3 text-sm">
        <TriangleAlert className="mt-0.5 size-5 shrink-0 text-warning" aria-hidden="true" />
        <p>
          <strong>Getting full.</strong> {near.map((i) => i.name).join(", ")}{" "}
          {near.length === 1 ? "is" : "are"} above 80% of the limit.
        </p>
      </div>
    );
  }
  return (
    <div className="flex items-start gap-3 rounded-lg border border-success/30 bg-success/10 p-3 text-sm">
      <CircleCheck className="mt-0.5 size-5 shrink-0 text-success" aria-hidden="true" />
      <p>
        <strong>All good.</strong> Every resource is inside its limit.
      </p>
    </div>
  );
}

export function UsageOverview({
  usage,
  onOverride,
}: {
  usage: LicenseUsage;
  onOverride?: (key: string) => void;
}) {
  const upload = usage.items.find((i) => i.key === "max_upload_mb");
  const cards = usage.items.filter((i) => i.key !== "max_upload_mb");
  return (
    <div className="space-y-4">
      <Verdict items={cards} />
      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
        {cards.map((item) => (
          <ResourceCard key={item.key} item={item} onOverride={onOverride} />
        ))}
      </div>
      <p className="text-xs text-muted-foreground">
        {upload
          ? `Largest single upload: ${upload.value === null ? "no limit" : formatAmount(upload.value, upload.unit)}. `
          : ""}
        {usage.activity
          ? `Last staff sign-in: ${usage.activity.last_staff_login_at ? formatDateTime(usage.activity.last_staff_login_at) : "never"}.`
          : ""}
      </p>
    </div>
  );
}
