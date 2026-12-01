import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, Info, ShieldAlert } from "lucide-react";
import { Skeleton } from "@/components/ui/skeleton";
import { api, errorMessage } from "@/lib/api";
import { cn } from "@/lib/utils";

export interface ImpactItem {
  label: string;
  count: number;
  severity: "blocker" | "warning" | "confirm";
  note?: string | null;
}

/** Body of every `/dependents` (and program-campus `/preview`) response. */
export interface Impact {
  items: ImpactItem[];
  total: number;
  blockingTotal: number;
  requiresConfirmation: boolean;
}

export const hasBlockers = (impact?: Impact) => !!impact && impact.blockingTotal > 0;

/** Impact of an operation, from a preview endpoint (GET, or POST with a body for what-if previews). */
export function useImpact(path: string | null, body?: unknown) {
  return useQuery({
    queryKey: ["impact", path, body ?? null],
    enabled: !!path,
    retry: false,
    gcTime: 0, // never show a stale count: always ask the API for the current impact
    queryFn: async () => (body === undefined ? await api.get<Impact>(path!) : await api.post<Impact>(path!, body)).data,
  });
}

function Group({
  title, icon, tone, items,
}: { title: string; icon: React.ReactNode; tone: string; items: ImpactItem[] }) {
  if (items.length === 0) return null;
  return (
    <div role="group" aria-label={title} className={cn("rounded-md border p-3 text-sm", tone)}>
      <p className="flex items-center gap-2 font-medium">
        {icon}
        {title}
      </p>
      <ul className="mt-1.5 space-y-0.5 pl-6">
        {items.map((i) => (
          <li key={i.label} className="list-disc">
            {i.note ? i.note : <><span className="font-medium tabular-nums">{i.count}</span> {i.label}</>}
          </li>
        ))}
      </ul>
    </div>
  );
}

/**
 * What an operation will affect, before the administrator confirms. Blockers (the operation is
 * refused until resolved), confirmations and warnings are shown separately. Display only: the
 * API refuses blocked operations on its own, from the same calculation.
 */
export function ImpactPanel({
  impact, loading, error, className, confirmTitle = "Needs your confirmation",
}: { impact?: Impact; loading?: boolean; error?: unknown; className?: string; confirmTitle?: string }) {
  if (loading) return <Skeleton className={cn("h-16 w-full", className)} />;
  if (error) {
    return <p role="alert" className="text-sm text-danger-text">Could not check what depends on this: {errorMessage(error)}</p>;
  }
  if (!impact) return null;
  const active = impact.items.filter((i) => i.count > 0);
  if (active.length === 0) {
    return <p className={cn("text-sm text-muted-foreground", className)}>Nothing else depends on this.</p>;
  }
  const of = (s: ImpactItem["severity"]) => active.filter((i) => i.severity === s);
  return (
    <div className={cn("space-y-2", className)} aria-live="polite">
      <Group
        title="This cannot be done until these are resolved"
        icon={<ShieldAlert className="size-4" aria-hidden />}
        tone="border-danger/40 bg-danger-subtle text-danger-text"
        items={of("blocker")}
      />
      <Group
        title={confirmTitle}
        icon={<AlertTriangle className="size-4" aria-hidden />}
        tone="border-warning/40 bg-warning-subtle text-warning-text"
        items={of("confirm")}
      />
      <Group
        title="Also affected (nothing is changed or removed)"
        icon={<Info className="size-4" aria-hidden />}
        tone="border-border bg-muted text-foreground"
        items={of("warning")}
      />
    </div>
  );
}
