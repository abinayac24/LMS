// Super Admin platform API (spec section 17: API access lives here, never in pages). Every call
// goes through `withAccessToken`, so the in-memory token is refreshed through the single-flight
// refresh and is never placed anywhere but the Authorization header.
import { request, requestPage, type Page } from "@/api/client";
import { withAccessToken } from "@/auth/session";

const BASE = "/api/v1/platform";

export type QueryValue = string | number | boolean | null | undefined;
export type QueryParams = Record<string, QueryValue>;

export function withQuery(path: string, params: QueryParams = {}): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== "") {
      search.set(key, String(value));
    }
  }
  const text = search.toString();
  return text ? `${path}?${text}` : path;
}

function auth(token: string, headers: Record<string, string> = {}): RequestInit {
  return { headers: { Authorization: `Bearer ${token}`, ...headers } };
}

export function getJson<T>(path: string): Promise<T> {
  return withAccessToken((token) => request<T>(`${BASE}${path}`, auth(token)));
}

export function getPage<T>(path: string, params: QueryParams = {}): Promise<Page<T>> {
  return withAccessToken((token) =>
    requestPage<T>(withQuery(`${BASE}${path}`, params), auth(token)),
  );
}

export function send<T>(
  method: "POST" | "PATCH" | "PUT" | "DELETE",
  path: string,
  body?: unknown,
  options: { idempotencyKey?: string } = {},
): Promise<T> {
  return withAccessToken((token) => {
    const headers: Record<string, string> = { Authorization: `Bearer ${token}` };
    if (body !== undefined) {
      headers["Content-Type"] = "application/json";
    }
    if (options.idempotencyKey) {
      headers["Idempotency-Key"] = options.idempotencyKey;
    }
    return request<T>(`${BASE}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  });
}

// ------------------------------------- types ---------------------------------------------------

export type AccountStatus = "INVITED" | "ACTIVE" | "SUSPENDED" | "DEACTIVATED";
export type AssignmentStatus = "ACTIVE" | "SUSPENDED" | "REVOKED";
export type InvitationStatus = "PENDING" | "ACCEPTED" | "REVOKED";
export type HealthStatus = "ok" | "degraded" | "down";

export const SUSPEND_REASONS = [
  { value: "security_concern", label: "Security concern" },
  { value: "policy_violation", label: "Policy violation" },
  { value: "left_company", label: "Left the company" },
  { value: "other", label: "Other" },
] as const;
export type SuspendReason = (typeof SUSPEND_REASONS)[number]["value"];

export interface RoleAssignment {
  assignment_id: string;
  role_id: string;
  code: string;
  name: string;
  status: AssignmentStatus;
  expires_at: string | null;
}

export interface PlatformUser {
  id: string;
  email: string;
  full_name: string;
  status: AccountStatus;
  created_at: string;
  roles: RoleAssignment[];
}

export interface PlatformUserDetail extends PlatformUser {
  // Present only when the caller may view assignments (role_assignment.view_all).
  effective_permissions: string[] | null;
}

export interface PlatformSession {
  id: string;
  created_at: string;
  last_used_at: string;
  expires_at: string;
  revoked_at: string | null;
  revoked_reason: string | null;
  // "Firefox on Windows": the raw user agent and the IP address are never sent (ADR-0036).
  device: string | null;
  active: boolean;
}

export interface Invitation {
  id: string;
  scope: "platform" | "organization" | "workspace";
  organization_id: string | null;
  workspace_id: string | null;
  email: string;
  role_id: string;
  status: InvitationStatus;
  expires_at: string;
  last_sent_at: string | null;
  resend_count: number;
  created_at: string;
  email_queued?: boolean | null;
}

export interface PlatformRole {
  id: string;
  code: string;
  name: string;
  description: string | null;
  is_system: boolean;
  permission_count: number;
  active_assignment_count: number;
  created_at: string;
  updated_at: string;
  version: number;
}

export interface PlatformRoleDetail extends PlatformRole {
  permissions: string[];
}

export interface Permission {
  id: string;
  code: string;
  description: string;
  resource: string;
  action: string;
}

export interface AuthorizationEvent {
  id: string;
  occurred_at: string;
  action: string;
  resource_type: string;
  resource_id: string | null;
  actor_user_id: string | null;
  actor_name: string | null;
  before_values: Record<string, unknown> | null;
  after_values: Record<string, unknown> | null;
  reason: string | null;
  request_id: string | null;
}

export interface DashboardSummary {
  organizations: { total: number; active: number; suspended: number };
  workspaces: { total: number; active: number };
  platform_users: { total: number; active: number; suspended: number };
  active_platform_sessions: number;
  pending_invitations: { platform: number; tenant: number };
}

export interface DashboardHealth {
  api: HealthStatus;
  database: HealthStatus;
  redis: HealthStatus;
  worker: HealthStatus;
  checked_at: string;
}

// ------------------------------------- platform users ------------------------------------------

export const listUsers = (params: QueryParams) => getPage<PlatformUser>("/users", params);
export const getUser = (id: string) => getJson<PlatformUserDetail>(`/users/${id}`);
export const suspendUser = (id: string, reason: SuspendReason) =>
  send<PlatformUserDetail>("POST", `/users/${id}/suspend`, { reason_code: reason });
export const reactivateUser = (id: string, reason: SuspendReason) =>
  send<PlatformUserDetail>("POST", `/users/${id}/reactivate`, { reason_code: reason });
export const listUserSessions = (id: string, params: QueryParams) =>
  getPage<PlatformSession>(`/users/${id}/sessions`, params);
export const revokeUserSession = (id: string, sessionId: string) =>
  send<{ revoked: number }>("POST", `/users/${id}/sessions/${sessionId}/revoke`);
export const revokeAllUserSessions = (id: string) =>
  send<{ revoked: number }>("POST", `/users/${id}/sessions/revoke-all`);
export const assignRole = (
  id: string,
  input: { role_id: string; expires_at: string | null },
  idempotencyKey: string,
) => send<RoleAssignment>("POST", `/users/${id}/assignments`, input, { idempotencyKey });
export const changeAssignment = (assignmentId: string, change: "suspend" | "restore" | "revoke") =>
  send<RoleAssignment>("POST", `/assignments/${assignmentId}/${change}`);

// ------------------------------------- invitations ---------------------------------------------

export const listInvitations = (params: QueryParams) => getPage<Invitation>("/invitations", params);
export const invitePlatformUser = (
  input: { email: string; role_id: string },
  idempotencyKey: string,
) => send<Invitation>("POST", "/invitations", { scope: "platform", ...input }, { idempotencyKey });
export const resendInvitation = (id: string, idempotencyKey: string) =>
  send<Invitation>("POST", `/invitations/${id}/resend`, undefined, { idempotencyKey });
export const revokeInvitation = (id: string) =>
  send<Invitation>("POST", `/invitations/${id}/revoke`);

// ------------------------------------- roles and permissions -----------------------------------

export const listRoles = (params: QueryParams) => getPage<PlatformRole>("/roles", params);
export const getRole = (id: string) => getJson<PlatformRoleDetail>(`/roles/${id}`);
export const createRole = (
  input: { code: string; name: string; description: string | null; permission_codes: string[] },
  idempotencyKey: string,
) => send<PlatformRoleDetail>("POST", "/roles", input, { idempotencyKey });
export const updateRole = (
  id: string,
  input: { name?: string; description?: string | null; version: number },
) => send<PlatformRoleDetail>("PATCH", `/roles/${id}`, input);
export const setRolePermissions = (
  id: string,
  input: { permission_codes: string[]; version: number },
) => send<PlatformRoleDetail>("PUT", `/roles/${id}/permissions`, input);
export const deleteRole = (id: string) => send<null>("DELETE", `/roles/${id}`);
export const listPermissions = (params: QueryParams) => getPage<Permission>("/permissions", params);
export const listAuthorizationHistory = (params: QueryParams) =>
  getPage<AuthorizationEvent>("/authorization-history", params);

// ------------------------------------- notification management ---------------------------------

export type MailSecurity = "none" | "starttls" | "ssl";

// What outgoing mail uses now. The password is write-only: the server only says whether one is set.
export interface EmailSettings {
  source: "portal" | "environment" | "none";
  host: string | null;
  port: number | null;
  security: MailSecurity | null;
  username: string | null;
  password_set: boolean;
  mail_from: string | null;
  // null until something is saved in the portal.
  version: number | null;
  updated_at: string | null;
  // false when the server has no encryption key: a password then cannot be saved.
  encryption_available: boolean;
}

export interface SaveEmailSettingsInput {
  host: string;
  port: number;
  security: MailSecurity;
  username: string | null;
  // Omitted: keep the stored password.
  password?: string;
  mail_from: string;
  version: number | null;
}

export const getEmailSettings = () => getJson<EmailSettings>("/notification-settings/email");
export const saveEmailSettings = (input: SaveEmailSettingsInput) =>
  send<EmailSettings>("PUT", "/notification-settings/email", input);
export const resetEmailSettings = () =>
  send<EmailSettings>("DELETE", "/notification-settings/email");
export const sendTestEmail = () =>
  send<{ source: "portal" | "environment" }>("POST", "/notification-settings/email/test");

// ------------------------------------- dashboard -----------------------------------------------

export const getDashboardSummary = () => getJson<DashboardSummary>("/dashboard/summary");
export const getDashboardHealth = () => getJson<DashboardHealth>("/dashboard/health");

// ----------------------------------- organizations ---------------------------------------------

export type OrganizationType =
  "CORPORATE" | "UNIVERSITY" | "EDUCATION_GROUP" | "SINGLE_INSTITUTION" | "TRAINING_PROVIDER";

export type OrganizationStatus = "ACTIVE" | "SUSPENDED";
export type ProvisioningStatus = "READY" | "PROVISIONING" | "FAILED";

export interface OrganizationListItem {
  id: string;
  name: string;
  code: string;
  type: OrganizationType;
  status: OrganizationStatus;
  provisioning_status: ProvisioningStatus;
  max_workspaces: number;
  active_workspaces: number;
  created_at: string;
  updated_at: string;
}

export interface CreateOrganizationPayload {
  name: string;
  code: string;
  type: OrganizationType;
  max_workspaces: number;
  billing_currency: string;
  timezone?: string;
  locale?: string;
  date_format?: "YYYY-MM-DD" | "DD/MM/YYYY" | "MM/DD/YYYY";
  website?: string;
  description?: string;
  legal_name?: string;
  registration_number?: string;
  tax_id?: string;
  country?: string;
  registered_address_line1?: string;
  registered_address_line2?: string;
  registered_city?: string;
  registered_state?: string;
  registered_postal_code?: string;
  primary_contact_name?: string;
  primary_contact_designation?: string;
  primary_contact_email?: string;
  primary_contact_phone?: string;
  primary_contact_alternate_phone?: string;
  billing_same_as_registered?: boolean;
  billing_address_line1?: string;
  billing_address_line2?: string;
  billing_city?: string;
  billing_state?: string;
  billing_postal_code?: string;
  billing_country?: string;
  billing_contact_name?: string;
  billing_contact_email?: string;
  billing_contact_phone?: string;
  admin_email: string;
  admin_full_name: string;
  lead_source?: string;
  internal_notes?: string;
}

export interface CreateOrganizationResponse {
  organization: OrganizationListItem;
  invitation: {
    id: string;
    email: string;
    role: string;
    email_queued: boolean;
  };
}

export interface OrganizationDetail extends OrganizationListItem {
  version: number;
  timezone: string;
  locale: string;
  date_format: "YYYY-MM-DD" | "DD/MM/YYYY" | "MM/DD/YYYY";
  website: string | null;
  description: string | null;
  logo_reference: string | null;
  legal_name: string | null;
  registration_number: string | null;
  tax_id: string | null;
  registered_address_line1: string | null;
  registered_address_line2: string | null;
  registered_city: string | null;
  registered_state: string | null;
  registered_postal_code: string | null;
  country: string | null;
  primary_contact_name: string | null;
  primary_contact_designation: string | null;
  primary_contact_email: string | null;
  primary_contact_phone: string | null;
  primary_contact_alternate_phone: string | null;
  billing_same_as_registered: boolean;
  billing_address_line1: string | null;
  billing_address_line2: string | null;
  billing_city: string | null;
  billing_state: string | null;
  billing_postal_code: string | null;
  billing_country: string | null;
  billing_contact_name: string | null;
  billing_contact_email: string | null;
  billing_contact_phone: string | null;
  billing_currency: string;
  admin_email?: string | null;
  admin_invitation_status?: string | null;
  created_by: string | null;
  updated_by: string | null;
}

export interface UpdateOrganizationPayload {
  version: number;
  name?: string;
  type?: OrganizationType;
  max_workspaces?: number;
  billing_currency?: string;
  timezone?: string;
  locale?: string;
  date_format?: "YYYY-MM-DD" | "DD/MM/YYYY" | "MM/DD/YYYY";
  website?: string | null;
  description?: string | null;
  logo_reference?: string | null;
  legal_name?: string | null;
  registration_number?: string | null;
  tax_id?: string | null;
  registered_address_line1?: string | null;
  registered_address_line2?: string | null;
  registered_city?: string | null;
  registered_state?: string | null;
  registered_postal_code?: string | null;
  country?: string | null;
  primary_contact_name?: string | null;
  primary_contact_designation?: string | null;
  primary_contact_email?: string | null;
  primary_contact_phone?: string | null;
  primary_contact_alternate_phone?: string | null;
  billing_same_as_registered?: boolean;
  billing_address_line1?: string | null;
  billing_address_line2?: string | null;
  billing_city?: string | null;
  billing_state?: string | null;
  billing_postal_code?: string | null;
  billing_country?: string | null;
  billing_contact_name?: string | null;
  billing_contact_email?: string | null;
  billing_contact_phone?: string | null;
  admin_email?: string | null;
  resend_admin_invitation?: boolean;
  revoke_previous_admin?: boolean;
}

export interface CustomerProfile {
  organization_id: string;
  lead_source: string | null;
  internal_notes: string | null;
  account_manager_id: string | null;
  account_manager_name?: string | null;
  created_at: string;
  updated_at: string;
  version: number;
}

export interface UpdateCustomerProfilePayload {
  version: number;
  lead_source?: string | null;
  internal_notes?: string | null;
  account_manager_id?: string | null;
}

export const listOrganizations = (params: QueryParams = {}) =>
  getPage<OrganizationListItem>("/organizations", params);

export const getOrganization = (orgId: string) =>
  getJson<OrganizationDetail>(`/organizations/${orgId}`);

export const updateOrganizationProfile = (orgId: string, payload: UpdateOrganizationPayload) =>
  send<OrganizationDetail>("PATCH", `/organizations/${orgId}/profile`, payload);

export const suspendOrganization = (orgId: string, reason: string) =>
  send<OrganizationDetail>("POST", `/organizations/${orgId}/suspend`, { reason });

export const activateOrganization = (orgId: string, reason: string) =>
  send<OrganizationDetail>("POST", `/organizations/${orgId}/activate`, { reason });

export const getCrmProfile = (orgId: string) =>
  getJson<CustomerProfile>(`/organizations/${orgId}/crm`);

export const updateCrmProfile = (orgId: string, payload: UpdateCustomerProfilePayload) =>
  send<CustomerProfile>("PATCH", `/organizations/${orgId}/crm`, payload);

export const createOrganization = (payload: CreateOrganizationPayload, idempotencyKey?: string) =>
  send<CreateOrganizationResponse>("POST", "/organizations", payload, {
    idempotencyKey,
  });

export const deleteOrganization = (orgId: string) =>
  send<{ deleted: boolean }>("DELETE", `/organizations/${orgId}`);
