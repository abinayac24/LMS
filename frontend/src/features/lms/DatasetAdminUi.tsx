import * as React from "react";
import { Skeleton } from "@/components/ui/skeleton";
import { cn } from "@/lib/utils";

/** Moodle-style underlined horizontal tabs (the shared Tabs primitives are used; only the look differs). */
export const TAB_LIST = "flex h-auto w-full flex-wrap items-end justify-start gap-0 rounded-none border-b border-border bg-transparent p-0";
export const TAB_TRIGGER =
  "relative -mb-px h-9 rounded-none border-b-2 border-transparent bg-transparent px-4 py-0 text-sm font-medium text-muted-foreground shadow-none transition-colors hover:text-foreground focus-visible:outline-2 focus-visible:outline-ring data-[state=active]:border-primary data-[state=active]:bg-transparent data-[state=active]:text-primary data-[state=active]:shadow-none";

/** Compact summary panel: small caption, one figure, one line of context. */
export function StatPanel({ label, value, hint, testId, tone = "default" }: {
  label: string; value: number; hint: string; testId: string; tone?: "default" | "danger";
}) {
  return (
    <div data-testid={testId} className="rounded-md border border-border bg-card px-4 py-3">
      <p className="text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">{label}</p>
      <p className={cn("mt-1 text-2xl font-semibold leading-none tabular-nums", tone === "danger" && value > 0 && "text-danger-text")} aria-label={`${label}: ${value}`}>{value}</p>
      <p className="mt-1 text-xs text-muted-foreground">{hint}</p>
    </div>
  );
}

/** Section with a heading bar, used for aligned label/value information. */
export function AdminSection({ title, action, children, className }: { title: string; action?: React.ReactNode; children: React.ReactNode; className?: string }) {
  return (
    <section aria-label={title} className={cn("rounded-md border border-border bg-card", className)}>
      <div className="flex items-center justify-between gap-2 border-b border-border px-4 py-2.5">
        <h2 className="text-sm font-semibold">{title}</h2>
        {action}
      </div>
      <div className="p-4">{children}</div>
    </section>
  );
}

export function InfoItem({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="min-w-0 space-y-0.5">
      <dt className="text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">{label}</dt>
      <dd className="break-words text-sm">{children}</dd>
    </div>
  );
}

export function PageSkeleton() {
  return (
    <div role="status" aria-busy="true" aria-label="Loading dataset setup" className="space-y-4">
      <Skeleton className="h-16 w-full" />
      <Skeleton className="h-9 w-full" />
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">{Array.from({ length: 4 }, (_, i) => <Skeleton key={i} className="h-20" />)}</div>
      <Skeleton className="h-48 w-full" />
    </div>
  );
}
