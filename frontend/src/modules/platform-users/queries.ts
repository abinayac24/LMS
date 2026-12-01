import { useQuery } from "@tanstack/react-query";

import { listRoles, listUsers } from "@/api/platform";

// Query keys: mutations invalidate by prefix, so a change refreshes every view that shows it.
export const USERS_KEY = ["platform-users"] as const;
export const USER_KEY = ["platform-user"] as const;
export const SESSIONS_KEY = ["platform-user-sessions"] as const;
export const INVITATIONS_KEY = ["platform-invitations"] as const;
export const ROLE_OPTIONS_KEY = ["platform-role-options"] as const;

// The roles offered in dropdowns (invite, assign, filter). One page is enough for a role catalog.
export function useRoleOptions(enabled = true) {
  return useQuery({
    queryKey: ROLE_OPTIONS_KEY,
    queryFn: () => listRoles({ page_size: 100, sort_by: "name", sort_order: "asc" }),
    enabled,
    staleTime: 30_000,
  });
}

export function usePlatformUserOptions(enabled = true) {
  return useQuery({
    queryKey: [...USERS_KEY, "options"],
    queryFn: () => listUsers({ page_size: 100, status: "ACTIVE" }),
    enabled,
    staleTime: 30_000,
  });
}
