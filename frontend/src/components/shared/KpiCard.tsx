import type { LucideIcon } from "lucide-react";
import type { ReactNode } from "react";

import { Card, Skeleton } from "@/components/ui/primitives";

interface KpiCardProps {
  label: string;
  value: number | string | null;
  icon?: LucideIcon;
  // A short line under the value, e.g. "3 active · 1 suspended".
  detail?: ReactNode;
  loading?: boolean;
}

// One headline number. A zero is shown as a zero (with the detail explaining it), never hidden.
export function KpiCard({ label, value, icon: Icon, detail, loading = false }: KpiCardProps) {
  return (
    <Card className="p-4">
      <div className="flex items-center justify-between gap-2">
        <p className="text-sm text-muted-foreground">{label}</p>
        {Icon ? <Icon className="size-4 text-muted-foreground" aria-hidden="true" /> : null}
      </div>
      {loading ? (
        <Skeleton className="mt-2 h-8 w-20" />
      ) : (
        <p className="mt-1 text-3xl font-semibold tabular-nums">{value ?? "—"}</p>
      )}
      {detail && !loading ? <p className="mt-1 text-xs text-muted-foreground">{detail}</p> : null}
    </Card>
  );
}
