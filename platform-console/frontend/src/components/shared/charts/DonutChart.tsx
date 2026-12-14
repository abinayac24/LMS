// A donut chart drawn as SVG (no chart library: ADR-0014). Colours come from the design tokens
// through Tailwind classes, never hex. It is an image for assistive technology with a text
// alternative, and the numbers are always printed beside it, so colour is never the only signal.
import type { ReactNode } from "react";

export interface DonutSlice {
  label: string;
  value: number;
  // A Tailwind stroke class, e.g. "stroke-success".
  stroke: string;
  // The matching background class for the legend swatch, e.g. "bg-success".
  swatch: string;
}

interface DonutChartProps {
  slices: readonly DonutSlice[];
  // Printed in the middle of the ring.
  centre?: ReactNode;
  // What the chart shows, for screen readers ("Students: 120 of 500 used").
  summary: string;
  size?: number;
}

const RADIUS = 40;
const CIRCUMFERENCE = 2 * Math.PI * RADIUS;

export function DonutChart({ slices, centre, summary, size = 132 }: DonutChartProps) {
  const total = slices.reduce((sum, slice) => sum + Math.max(slice.value, 0), 0);
  let offset = 0;
  return (
    <div className="flex items-center gap-4">
      <div className="relative shrink-0" style={{ width: size, height: size }}>
        <svg viewBox="0 0 100 100" width={size} height={size} role="img" aria-label={summary}>
          <circle
            cx="50"
            cy="50"
            r={RADIUS}
            fill="none"
            strokeWidth="14"
            className="stroke-muted"
          />
          {total > 0
            ? slices.map((slice) => {
                const length = (Math.max(slice.value, 0) / total) * CIRCUMFERENCE;
                const circle = (
                  <circle
                    key={slice.label}
                    cx="50"
                    cy="50"
                    r={RADIUS}
                    fill="none"
                    strokeWidth="14"
                    strokeDasharray={`${length} ${CIRCUMFERENCE - length}`}
                    strokeDashoffset={-offset}
                    transform="rotate(-90 50 50)"
                    className={slice.stroke}
                  />
                );
                offset += length;
                return length > 0 ? circle : null;
              })
            : null}
        </svg>
        {centre ? (
          <div className="absolute inset-0 flex items-center justify-center text-center text-sm font-semibold tabular-nums">
            {centre}
          </div>
        ) : null}
      </div>
      <ul className="space-y-1 text-sm">
        {slices.map((slice) => (
          <li key={slice.label} className="flex items-center gap-2">
            <span className={`inline-block size-3 rounded-sm ${slice.swatch}`} aria-hidden="true" />
            <span className="text-muted-foreground">{slice.label}</span>
            <span className="font-medium tabular-nums">{slice.value.toLocaleString()}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
