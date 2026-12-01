import { useQuery } from "@tanstack/react-query";

import { listPermissions } from "@/api/platform";

// Query keys: mutations invalidate by prefix, so a change refreshes every view that shows it.
export const ROLES_KEY = ["platform-roles"] as const;
export const ROLE_KEY = ["platform-role"] as const;
export const PERMISSIONS_KEY = ["platform-permissions"] as const;
export const HISTORY_KEY = ["authorization-history"] as const;

// The whole catalog in one page (it is a few dozen codes): used by the role form and the catalog
// filter.
export function usePermissionCatalog(enabled = true) {
  return useQuery({
    queryKey: [...PERMISSIONS_KEY, "all"],
    queryFn: () => listPermissions({ page_size: 100, sort_by: "code", sort_order: "asc" }),
    enabled,
    staleTime: 60_000,
  });
}

// What the server's refusals mean, in words (never names a permission, as the server does not).
export const ROLE_ERROR_MESSAGES = {
  ROLE_IN_USE:
    "This role is assigned to someone or offered in a pending invitation. Remove those first.",
  SYSTEM_ROLE_READ_ONLY: "System roles cannot be changed.",
  CANNOT_CHANGE_OWN_ROLE: "You cannot change a role you hold yourself.",
  LAST_FULL_AUTHORITY: "At least one active account must keep full administrative authority.",
  ESCALATION_DENIED: "This would exceed your own permissions.",
  VERSION_CONFLICT: "Someone else changed this role. Reload the page and try again.",
  ROLE_CODE_TAKEN: "A role with this code already exists.",
  ROLE_NOT_FOUND: "This role no longer exists.",
  UNKNOWN_PERMISSION: "One of the selected permissions no longer exists. Reload and try again.",
  IDEMPOTENCY_IN_PROGRESS: "This role is already being created. Wait a moment.",
} as const;

// "role_assignment" -> "Role assignment"
export function resourceLabel(resource: string): string {
  const text = resource.replace(/_/g, " ");
  return text.charAt(0).toUpperCase() + text.slice(1);
}

export function actionLabel(action: string): string {
  return action.replace(/_/g, " ");
}
