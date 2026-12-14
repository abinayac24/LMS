// How a license status is worded and coloured, in one place. The word is always printed:
// colour is never the only signal.
import type { LicenseStatus } from "@/api/platform";

export const STATUS_LABEL: Record<LicenseStatus, string> = {
  active: "Active",
  in_grace: "In grace",
  restricted: "Expired / restricted",
  suspended: "Suspended",
};

export const STATUS_TONE: Record<LicenseStatus, "success" | "warning" | "danger" | "neutral"> = {
  active: "success",
  in_grace: "warning",
  restricted: "danger",
  suspended: "danger",
};

export const STATUS_HELP: Record<LicenseStatus, string> = {
  active: "The plan is running and every included module works.",
  in_grace:
    "The plan has ended but the grace period has not. Everything still works; renew before it ends.",
  restricted:
    "The plan and its grace period are over. Each module follows its after-grace setting until the institution renews, upgrades or downgrades.",
  suspended:
    "Staff on the institution app can sign in and view everything but cannot create, change or delete. Students keep learning as usual.",
};

export const EVENT_LABEL: Record<string, string> = {
  created: "License issued",
  upgraded: "Plan upgraded",
  downgraded: "Plan downgraded",
  plan_changed: "Plan changed",
  renewed: "Renewed",
  extended: "Term extended",
  grace_changed: "Grace period changed",
  override_added: "Override added",
  override_revoked: "Override revoked",
  override_billed: "Paid override invoiced",
  override_activated: "Override activated",
  override_held: "Override back on hold (payment reversed)",
  override_revoked_unpaid: "Override revoked (invoice unpaid)",
  override_expired: "Override ended (end date)",
  suspended: "Suspended",
  reactivated: "Reactivated",
  key_regenerated: "Key regenerated",
  domain_bound: "Domain binding changed",
  exported: "Signed license exported",
  expiry_warning: "Expiry warning",
  grace_entered: "Entered grace period",
  restricted: "Became restricted",
  restored: "Back to active",
};

// "3 days 4 hours" style countdown for the grace period, or null when it is not running.
export function remaining(until: string | null, now: number): string | null {
  if (!until) return null;
  const ms = new Date(until).getTime() - now;
  if (Number.isNaN(ms)) return null;
  if (ms <= 0) return "ended";
  const days = Math.floor(ms / 86_400_000);
  const hours = Math.floor((ms % 86_400_000) / 3_600_000);
  if (days > 0) return `${days} day${days === 1 ? "" : "s"} ${hours} h left`;
  const minutes = Math.floor((ms % 3_600_000) / 60_000);
  return `${hours} h ${minutes} min left`;
}
