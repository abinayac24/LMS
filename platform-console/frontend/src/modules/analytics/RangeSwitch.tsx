// The global time-range control: All Time | 7d | 30d | 90d | 1y. The selected one is dark and is
// announced with aria-pressed, so colour is never the only signal.
import { ANALYTICS_RANGES, type AnalyticsRange } from "@/api/platform";
import { RANGE_LABEL } from "@/modules/analytics/format";

export function RangeSwitch({
  value,
  onChange,
}: {
  value: AnalyticsRange;
  onChange: (range: AnalyticsRange) => void;
}) {
  return (
    <div
      role="group"
      aria-label="Time range"
      className="inline-flex rounded-md border border-border bg-card p-0.5 print:hidden"
    >
      {ANALYTICS_RANGES.map((range) => {
        const active = range === value;
        return (
          <button
            key={range}
            type="button"
            aria-pressed={active}
            onClick={() => onChange(range)}
            className={`rounded px-3 py-1.5 text-sm font-medium focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none ${
              active
                ? "bg-foreground text-background"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            {RANGE_LABEL[range]}
          </button>
        );
      })}
    </div>
  );
}
