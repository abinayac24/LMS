import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  activateOrganization,
  createOrganization,
  deleteOrganization,
  getCrmProfile,
  getOrganization,
  listOrganizations,
  suspendOrganization,
  updateCrmProfile,
  updateOrganizationProfile,
  type CreateOrganizationPayload,
  type QueryParams,
  type UpdateCustomerProfilePayload,
  type UpdateOrganizationPayload,
} from "@/api/platform";

export const ORGANIZATIONS_KEY = ["platform", "organizations"] as const;
export const ORGANIZATION_KEY = ["platform", "organization"] as const;
export const CRM_PROFILE_KEY = ["platform", "crm-profile"] as const;

export function useOrganizations(params: QueryParams = {}) {
  return {
    queryKey: [...ORGANIZATIONS_KEY, params] as const,
    queryFn: () => listOrganizations(params),
  };
}

export function useOrganization(orgId: string) {
  return useQuery({
    queryKey: [...ORGANIZATION_KEY, orgId],
    queryFn: () => getOrganization(orgId),
    enabled: Boolean(orgId),
  });
}

export function useCrmProfile(orgId: string, enabled = true) {
  return useQuery({
    queryKey: [...CRM_PROFILE_KEY, orgId],
    queryFn: () => getCrmProfile(orgId),
    enabled: Boolean(orgId) && enabled,
  });
}

export function useCreateOrganization() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({
      payload,
      idempotencyKey,
    }: {
      payload: CreateOrganizationPayload;
      idempotencyKey: string;
    }) => createOrganization(payload, idempotencyKey),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ORGANIZATIONS_KEY });
    },
  });
}

export function useUpdateOrganizationProfile(orgId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: UpdateOrganizationPayload) => updateOrganizationProfile(orgId, payload),
    onSuccess: (updated) => {
      queryClient.setQueryData([...ORGANIZATION_KEY, orgId], updated);
      void queryClient.invalidateQueries({ queryKey: ORGANIZATIONS_KEY });
    },
  });
}

export function useSuspendOrganization(orgId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (reason: string) => suspendOrganization(orgId, reason),
    onSuccess: (updated) => {
      queryClient.setQueryData([...ORGANIZATION_KEY, orgId], updated);
      void queryClient.invalidateQueries({ queryKey: ORGANIZATIONS_KEY });
    },
  });
}

export function useActivateOrganization(orgId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (reason: string) => activateOrganization(orgId, reason),
    onSuccess: (updated) => {
      queryClient.setQueryData([...ORGANIZATION_KEY, orgId], updated);
      void queryClient.invalidateQueries({ queryKey: ORGANIZATIONS_KEY });
    },
  });
}

export function useUpdateCrmProfile(orgId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: UpdateCustomerProfilePayload) => updateCrmProfile(orgId, payload),
    onSuccess: (updated) => {
      queryClient.setQueryData([...CRM_PROFILE_KEY, orgId], updated);
    },
  });
}

export function useDeleteOrganization(orgId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => deleteOrganization(orgId),
    onSuccess: () => {
      queryClient.removeQueries({ queryKey: [...ORGANIZATION_KEY, orgId] });
      void queryClient.invalidateQueries({ queryKey: ORGANIZATIONS_KEY });
    },
  });
}
