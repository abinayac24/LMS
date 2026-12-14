// Durations are stored as whole SECONDS and shown in the unit that fits: seconds, minutes, hours or
// days. A plan term and a grace period can therefore be a day or a few seconds, exactly.
export const DURATION_UNITS = [
  { value: "seconds", label: "seconds", seconds: 1 },
  { value: "minutes", label: "minutes", seconds: 60 },
  { value: "hours", label: "hours", seconds: 3600 },
  { value: "days", label: "days", seconds: 86400 },
] as const;

export type DurationUnit = (typeof DURATION_UNITS)[number]["value"];

export function unitSeconds(unit: DurationUnit): number {
  return DURATION_UNITS.find((u) => u.value === unit)?.seconds ?? 1;
}

// The largest unit that divides the total evenly (90 s stays 90 seconds; 7200 s is 2 hours).
export function splitDuration(totalSeconds: number): { amount: number; unit: DurationUnit } {
  for (const unit of [...DURATION_UNITS].reverse()) {
    if (totalSeconds >= unit.seconds && totalSeconds % unit.seconds === 0) {
      return { amount: totalSeconds / unit.seconds, unit: unit.value };
    }
  }
  return { amount: totalSeconds, unit: "seconds" };
}

export function formatDuration(totalSeconds: number | null | undefined): string {
  if (totalSeconds === null || totalSeconds === undefined) {
    return "No end date";
  }
  const { amount, unit } = splitDuration(totalSeconds);
  const label = amount === 1 ? unit.slice(0, -1) : unit;
  return `${amount} ${label}`;
}

// "2d 03h 04m 05s": a live countdown, exact to the second. Negative or zero shows "0s".
export function formatCountdown(milliseconds: number): string {
  const total = Math.max(0, Math.floor(milliseconds / 1000));
  const days = Math.floor(total / 86400);
  const hours = Math.floor((total % 86400) / 3600);
  const minutes = Math.floor((total % 3600) / 60);
  const seconds = total % 60;
  const pad = (n: number) => String(n).padStart(2, "0");
  if (days > 0) return `${days}d ${pad(hours)}h ${pad(minutes)}m ${pad(seconds)}s`;
  if (hours > 0) return `${hours}h ${pad(minutes)}m ${pad(seconds)}s`;
  if (minutes > 0) return `${minutes}m ${pad(seconds)}s`;
  return `${seconds}s`;
}

// The same state rule as the server (active until the term ends, grace until the grace ends, then
// restricted; suspended and cancelled are restricted), so a badge changes at the exact second.
export function lifecycleAt(
  status: string,
  termEnd: string | null,
  graceEndsAt: string | null,
  nowMs: number,
): "active" | "grace" | "restricted" {
  if (status !== "active") return "restricted";
  if (!termEnd || nowMs < new Date(termEnd).getTime()) return "active";
  if (graceEndsAt && nowMs < new Date(graceEndsAt).getTime()) return "grace";
  return "restricted";
}
