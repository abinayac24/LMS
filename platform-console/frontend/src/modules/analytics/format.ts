// Number, money and date wording for the analytics screens, in one place.
import type { AnalyticsRange } from "@/api/platform";

export const RANGE_LABEL: Record<AnalyticsRange, string> = {
  all: "All Time",
  "7d": "7d",
  "30d": "30d",
  "90d": "90d",
  "1y": "1y",
};

export const RANGE_WORDS: Record<Exclude<AnalyticsRange, "all">, string> = {
  "7d": "7 days",
  "30d": "30 days",
  "90d": "90 days",
  "1y": "year",
};

export function parseRange(value: string | null): AnalyticsRange {
  return value === "7d" || value === "30d" || value === "90d" || value === "1y" ? value : "all";
}

export function formatCount(value: number): string {
  return value.toLocaleString();
}

export function formatStorage(gb: number): string {
  if (gb >= 1024) {
    return `${(gb / 1024).toFixed(2)} TB`;
  }
  return `${gb >= 100 ? gb.toFixed(0) : gb.toFixed(1)} GB`;
}

// Money is stored in the smallest unit (paise / cents); shown per currency, never mixed.
export function formatMoney(minor: number, currency: string, compact = false): string {
  try {
    return new Intl.NumberFormat(undefined, {
      style: "currency",
      currency,
      maximumFractionDigits: compact ? 1 : 0,
      notation: compact ? "compact" : "standard",
    }).format(minor / 100);
  } catch {
    return `${currency} ${(minor / 100).toLocaleString()}`;
  }
}

export function formatChange(change: number): string {
  return `${change >= 0 ? "+" : ""}${change.toFixed(1)}%`;
}

// "2026-12-06" -> "6 Dec" (day / week buckets) or "Dec 26" (month buckets).
export function bucketLabel(iso: string, bucket: "day" | "week" | "month"): string {
  const date = new Date(`${iso}T00:00:00Z`);
  if (Number.isNaN(date.getTime())) {
    return iso;
  }
  return bucket === "month"
    ? date.toLocaleDateString(undefined, { month: "short", year: "2-digit", timeZone: "UTC" })
    : date.toLocaleDateString(undefined, { day: "numeric", month: "short", timeZone: "UTC" });
}
