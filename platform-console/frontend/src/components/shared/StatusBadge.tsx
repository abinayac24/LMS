import { Badge } from "@/components/ui/primitives";

type Tone = "neutral" | "success" | "warning" | "danger" | "info";

// One colour per status, used everywhere a status is shown. Colour is never the only signal: the
// status word is always printed.
const TONES: Record<string, Tone> = {
  ACTIVE: "success",
  ACCEPTED: "success",
  PENDING: "info",
  INVITED: "info",
  SUSPENDED: "warning",
  REVOKED: "danger",
  DEACTIVATED: "neutral",
  ENDED: "neutral",
  ok: "success",
  degraded: "warning",
  down: "danger",
};

const LABELS: Record<string, string> = {
  ok: "Operational",
  degraded: "Degraded",
  down: "Down",
};

export function StatusBadge({ status, label }: { status: string; label?: string }) {
  const text = label ?? LABELS[status] ?? status.charAt(0) + status.slice(1).toLowerCase();
  return <Badge tone={TONES[status] ?? "neutral"}>{text}</Badge>;
}
