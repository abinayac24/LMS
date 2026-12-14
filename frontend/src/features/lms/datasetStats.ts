// Pure helpers for the Dataset Setup overview (no React, so Node's test runner can check them). Everything is derived from the
// Dataset Setup response: nothing here invents a number.

export interface OverviewInput {
  defaults: { key: string }[];
  combined?: { key: string; importReady: boolean }[];
  items: { status: string; updatedAt: string }[];
}

export interface OverviewStats {
  available: number;
  imported: number;
  pending: number;
  failed: number;
  lastActivity: string | null;
}

export function overviewStats(input: OverviewInput): OverviewStats {
  const available = input.defaults.length + (input.combined ?? []).filter((c) => c.importReady).length;
  let imported = 0, pending = 0, failed = 0;
  let last: string | null = null;
  for (const i of input.items) {
    if (i.status === "completed") imported += 1;
    else if (i.status === "failed") failed += 1;
    else pending += 1; // pending | processing
    if (!last || new Date(i.updatedAt).getTime() > new Date(last).getTime()) last = i.updatedAt;
  }
  return { available, imported, pending, failed, lastActivity: last };
}

/** "just now", "5 min ago", "3 h ago", or the date for anything older than two days. */
export function relativeTime(iso: string, now: number = Date.now()): string {
  const t = new Date(iso).getTime();
  if (Number.isNaN(t)) return "at an unknown time";
  const s = Math.max(0, Math.round((now - t) / 1000));
  if (s < 45) return "just now";
  if (s < 3600) return `${Math.max(1, Math.round(s / 60))} min ago`;
  if (s < 172800) return `${Math.round(s / 3600)} h ago`;
  return `on ${new Date(t).toLocaleDateString()}`;
}

/** Progress of an import item as the stage the package reached; failed keeps the stage it stopped at. */
const STAGE_PCT: Record<string, number> = { uploaded: 15, validating: 35, ready: 55, importing: 80, completed: 100 };
export function importProgress(itemStatus: string, importStatus: string | null): number {
  if (itemStatus === "completed") return 100;
  if (importStatus && importStatus in STAGE_PCT) return STAGE_PCT[importStatus];
  return itemStatus === "pending" ? 5 : itemStatus === "processing" ? 25 : 0;
}

export interface CatalogSort { key: "title" | "level" | "status"; label: string }
export const SORTS: CatalogSort[] = [
  { key: "title", label: "Name (A–Z)" },
  { key: "level", label: "Level" },
  { key: "status", label: "Import status" },
];
const LEVEL_ORDER = ["beginner", "introductory", "intermediate", "advanced", "expert"];
const STATUS_ORDER = ["failed", "processing", "queued", "partial", "not_imported", "imported"];

export function sortEntries<T extends { title: string; level: string | null; institution?: { status: string } | null }>(rows: T[], key: CatalogSort["key"]): T[] {
  const byTitle = (a: T, b: T) => a.title.localeCompare(b.title);
  const copy = [...rows];
  if (key === "level") {
    const rank = (r: T) => { const i = LEVEL_ORDER.indexOf((r.level ?? "").toLowerCase()); return i < 0 ? LEVEL_ORDER.length : i; };
    return copy.sort((a, b) => rank(a) - rank(b) || byTitle(a, b));
  }
  if (key === "status") {
    const rank = (r: T) => { const i = STATUS_ORDER.indexOf(r.institution?.status ?? "not_imported"); return i < 0 ? STATUS_ORDER.length : i; };
    return copy.sort((a, b) => rank(a) - rank(b) || byTitle(a, b));
  }
  return copy.sort(byTitle);
}
