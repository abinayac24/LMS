// Used-versus-limit horizontal bars drawn as SVG (no chart library: ADR-0014). Each row is
// normalised to its OWN limit (100 % = the limit), so campuses (5) and students (5,000) are
// comparable. A bar past 100 % is capped at the edge and marked "over". The value and percentage
// are printed on every row and a table of the same numbers is the text alternative.
import type { LimitStatus } from "@/api/platform";

export interface LimitBarRow {
  key: string;
  name: string;
  used: number;
  limit: number | null;
  unit: string;
  status: LimitStatus;
  percent: number | null;
}

const FILL: Record<LimitStatus, string> = {
  unlimited: "fill-muted-foreground/50",
  ok: "fill-success",
  near: "fill-warning",
  at_limit: "fill-warning",
  over: "fill-danger",
};
const WORD: Record<LimitStatus, string> = {
  unlimited: "No limit",
  ok: "OK",
  near: "Near the limit",
  at_limit: "At the limit",
  over: "Over the limit",
};

export function formatAmount(value: number, unit: string): string {
  const text = Number.isInteger(value) ? value.toLocaleString() : value.toFixed(2);
  return unit === "count" ? text : `${text} ${unit}`;
}

export function LimitBars({ rows }: { rows: readonly LimitBarRow[] }) {
  const summary = rows
    .map(
      (r) =>
        `${r.name}: ${formatAmount(r.used, r.unit)} of ${
          r.limit === null ? "no limit" : formatAmount(r.limit, r.unit)
        }`,
    )
    .join("; ");
  return (
    <div>
      <ul className="space-y-3" role="img" aria-label={summary}>
        {rows.map((row) => {
          const width = row.percent === null ? 100 : Math.min(row.percent, 100);
          return (
            <li key={row.key}>
              <div className="mb-1 flex flex-wrap items-baseline justify-between gap-2 text-sm">
                <span className="font-medium">{row.name}</span>
                <span className="tabular-nums text-muted-foreground">
                  {formatAmount(row.used, row.unit)} /{" "}
                  {row.limit === null ? "no limit" : formatAmount(row.limit, row.unit)}
                  {row.percent !== null ? ` · ${row.percent}%` : ""} · {WORD[row.status]}
                </span>
              </div>
              <svg
                viewBox="0 0 100 6"
                preserveAspectRatio="none"
                className="h-2.5 w-full"
                aria-hidden="true"
              >
                <rect x="0" y="0" width="100" height="6" rx="3" className="fill-muted" />
                <rect
                  x="0"
                  y="0"
                  width={row.limit === null ? 100 : width}
                  height="6"
                  rx="3"
                  className={FILL[row.status]}
                  opacity={row.limit === null ? 0.35 : 1}
                />
              </svg>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
