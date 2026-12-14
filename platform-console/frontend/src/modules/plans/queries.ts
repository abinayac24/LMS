// Query keys: mutations invalidate by prefix, so a change refreshes every view that shows it.
export const PLANS_KEY = ["platform-plans"] as const;
export const PLAN_KEY = ["platform-plan"] as const;
export const PLAN_CATALOG_KEY = ["platform-plan-catalog"] as const;

// What the server's refusals mean, in words.
export const PLAN_ERROR_MESSAGES = {
  PLAN_NAME_EXISTS: "Another plan already has this name.",
  PLAN_CODE_EXISTS: "Another plan already has this code.",
  PLAN_NOT_FOUND: "This plan no longer exists.",
  PLAN_IN_USE: "Institutions are on this plan. Archive it instead of deleting it.",
  PLAN_STATUS_UNCHANGED: "The plan is already in that state.",
  VERSION_CONFLICT: "Someone else changed this plan. Reload the page and try again.",
  CORE_FEATURE_REQUIRED: "Core features cannot be removed from a plan.",
  UNKNOWN_FEATURE: "A selected feature no longer exists. Reload and try again.",
  UNKNOWN_LIMIT: "A limit no longer exists. Reload and try again.",
  APPLY_FAILED: "The institution service did not accept the plan. Try again.",
} as const;

export function formatPrice(minor: number, currency: string): string {
  try {
    return new Intl.NumberFormat(undefined, { style: "currency", currency }).format(minor / 100);
  } catch {
    return `${(minor / 100).toFixed(2)} ${currency}`;
  }
}

export const AFTER_GRACE_OPTIONS = [
  { value: "full", label: "Full access" },
  { value: "view_only", label: "View only" },
  { value: "hidden", label: "Hidden" },
] as const;
