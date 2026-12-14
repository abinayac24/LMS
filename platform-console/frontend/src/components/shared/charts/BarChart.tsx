// A vertical bar chart drawn as SVG (no chart library: ADR-0014). Token classes only; the axis
// carries the numbers and `summary` is the text alternative.
import { compact, niceScale } from "@/components/shared/charts/LineChart";

interface BarChartProps {
  labels: readonly string[];
  values: readonly number[];
  summary: string;
  // A Tailwind fill class, e.g. "fill-primary".
  fill?: string;
  height?: number;
}

const W = 400;
const PAD = { left: 44, right: 10, top: 10, bottom: 22 };

export function BarChart({
  labels,
  values,
  summary,
  fill = "fill-primary",
  height = 170,
}: BarChartProps) {
  const count = values.length;
  const { top, step } = niceScale(Math.max(0, ...values));
  const plotW = W - PAD.left - PAD.right;
  const plotH = height - PAD.top - PAD.bottom;
  const slot = count === 0 ? plotW : plotW / count;
  const barW = Math.max(2, Math.min(26, slot * 0.62));
  const y = (v: number) => PAD.top + plotH - (v / top) * plotH;
  const gridlines = Array.from({ length: Math.round(top / step) + 1 }, (_, i) => i * step);
  const shown = new Set([0, Math.floor((count - 1) / 2), count - 1]);

  return (
    <svg viewBox={`0 0 ${W} ${height}`} className="h-auto w-full" role="img" aria-label={summary}>
      {gridlines.map((g) => (
        <g key={g}>
          <line
            x1={PAD.left}
            x2={W - PAD.right}
            y1={y(g)}
            y2={y(g)}
            className="stroke-border"
            strokeWidth="1"
            strokeDasharray={g === 0 ? undefined : "3 3"}
          />
          <text
            x={PAD.left - 6}
            y={y(g) + 3}
            textAnchor="end"
            className="fill-muted-foreground"
            fontSize="9"
          >
            {compact(g)}
          </text>
        </g>
      ))}
      {values.map((v, i) => {
        const cx = PAD.left + slot * i + slot / 2;
        return (
          <g key={`${labels[i]}-${i}`}>
            <rect
              x={cx - barW / 2}
              y={y(v)}
              width={barW}
              height={Math.max(0, y(0) - y(v))}
              rx="2"
              className={fill}
            />
            {shown.has(i) ? (
              <text
                x={cx}
                y={height - 6}
                textAnchor="middle"
                className="fill-muted-foreground"
                fontSize="9"
              >
                {labels[i]}
              </text>
            ) : null}
          </g>
        );
      })}
    </svg>
  );
}
