// A line / area chart drawn as SVG (no chart library: ADR-0014). Colours come from the design
// tokens through Tailwind classes, never hex. It is an image for assistive technology with a text
// alternative, and the legend names every series, so colour is never the only signal.
export interface LineSeries {
  label: string;
  values: readonly number[];
  // A Tailwind stroke class, e.g. "stroke-primary", and its matching fill/background classes.
  stroke: string;
  fill?: string;
  swatch: string;
}

interface LineChartProps {
  // One label per point (already formatted, e.g. "12 Dec"). Only a few are printed on the axis.
  labels: readonly string[];
  series: readonly LineSeries[];
  summary: string;
  area?: boolean;
  formatValue?: (value: number) => string;
  height?: number;
}

const W = 400;
const PAD = { left: 44, right: 10, top: 10, bottom: 22 };

// A rounded-up axis maximum and a step, so the gridlines fall on friendly numbers.
export function niceScale(max: number, ticks = 4): { top: number; step: number } {
  if (!(max > 0)) {
    return { top: ticks, step: 1 };
  }
  const raw = max / ticks;
  const power = 10 ** Math.floor(Math.log10(raw));
  const unit = [1, 2, 2.5, 5, 10].find((m) => m * power >= raw) ?? 10;
  const step = unit * power;
  return { top: step * ticks, step };
}

export function compact(value: number): string {
  return new Intl.NumberFormat(undefined, { notation: "compact", maximumFractionDigits: 1 }).format(
    value,
  );
}

export function LineChart({
  labels,
  series,
  summary,
  area = false,
  formatValue = compact,
  height = 170,
}: LineChartProps) {
  const count = labels.length;
  const max = Math.max(0, ...series.flatMap((s) => s.values));
  const { top, step } = niceScale(max);
  const plotW = W - PAD.left - PAD.right;
  const plotH = height - PAD.top - PAD.bottom;
  const x = (i: number) => PAD.left + (count <= 1 ? plotW / 2 : (i / (count - 1)) * plotW);
  const y = (v: number) => PAD.top + plotH - (v / top) * plotH;
  const gridlines = Array.from({ length: Math.round(top / step) + 1 }, (_, i) => i * step);
  const shown = new Set([0, Math.floor((count - 1) / 2), count - 1]);

  return (
    <div>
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
              {formatValue(g)}
            </text>
          </g>
        ))}
        {labels.map((label, i) =>
          shown.has(i) ? (
            <text
              key={`${label}-${i}`}
              x={x(i)}
              y={height - 6}
              textAnchor={i === 0 ? "start" : i === count - 1 ? "end" : "middle"}
              className="fill-muted-foreground"
              fontSize="9"
            >
              {label}
            </text>
          ) : null,
        )}
        {series.map((s) => {
          if (s.values.length === 0) {
            return null;
          }
          const points = s.values.map((v, i) => `${x(i)},${y(v)}`);
          return (
            <g key={s.label}>
              {area && s.fill ? (
                <polygon
                  points={`${x(0)},${y(0)} ${points.join(" ")} ${x(s.values.length - 1)},${y(0)}`}
                  className={s.fill}
                  fillOpacity="0.15"
                />
              ) : null}
              <polyline
                points={points.join(" ")}
                fill="none"
                strokeWidth="2"
                strokeLinejoin="round"
                strokeLinecap="round"
                className={s.stroke}
              />
              {s.values.length === 1 ? (
                <circle cx={x(0)} cy={y(s.values[0] ?? 0)} r="3" className={s.stroke} />
              ) : null}
            </g>
          );
        })}
      </svg>
      {series.length > 1 || series[0]?.label ? (
        <ul className="mt-1 flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground">
          {series.map((s) => (
            <li key={s.label} className="flex items-center gap-1.5">
              <span className={`inline-block size-2 rounded-full ${s.swatch}`} aria-hidden="true" />
              {s.label}
            </li>
          ))}
        </ul>
      ) : null}
    </div>
  );
}
