// Super Admin platform API (spec section 17: API access lives here, never in pages). Every call
// goes through `withAccessToken`, so the in-memory token is refreshed through the single-flight
// refresh and is never placed anywhere but the Authorization header.
import { ApiError, request, requestPage, type Page } from "@/api/client";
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
  campuses: { total: number; active: number };
  platform_users: { total: number; active: number; suspended: number };
  active_platform_sessions: number;
  pending_invitations: { platform: number; tenant: number };
  licenses?: { active: number; in_grace: number; expiring_soon: number };
  revenue?: { month_minor: number; currency: string; overdue_invoices: number };
  plan_requests?: { pending: number };
}

export interface DashboardOrgItem {
  id: string;
  name: string;
  code: string;
  plan_name: string;
  status: string;
  /** Busiest plan limit in percent; null when unavailable or the plan has nothing to measure. */
  usage_percent?: number | null;
  primary_contact_name: string | null;
  primary_contact_email: string | null;
  expires_at: string | null;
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
export const getDashboardOrganizations = () =>
  getJson<DashboardOrgItem[]>("/dashboard/organizations");

// ----------------------------------- organizations ---------------------------------------------

export type OrganizationType =
  "CORPORATE" | "UNIVERSITY" | "EDUCATION_GROUP" | "SINGLE_INSTITUTION" | "TRAINING_PROVIDER";

export type OrganizationStatus = "ACTIVE" | "SUSPENDED";
export type ProvisioningStatus = "READY" | "PROVISIONING" | "FAILED";

/** An institution's plan, as the console shows it (null: no plan, so no restrictions). */
export interface SubscriptionSummary {
  plan_id: string;
  plan_code: string;
  plan_name: string;
  status: "active" | "suspended" | "cancelled";
  term_start: string | null;
  term_end: string | null;
  grace_seconds: number | null;
  state?: LifecycleState | null;
}

export type LifecycleState = "active" | "grace" | "restricted";

export interface SubscriptionHistoryEntry {
  source: string;
  term_start: string;
  term_end: string | null;
  plan_code: string;
  reason: string | null;
  created_at: string;
}

export interface SubscriptionDetail {
  organization_id: string;
  plan_id: string;
  plan_code: string;
  plan_name: string;
  plan_term_seconds: number | null;
  status: "active" | "suspended" | "cancelled";
  enforcement_mode: "report_only" | "enforce";
  // A licensed institution is always enforced; its License Key lives under License Management.
  licensed?: boolean;
  state: LifecycleState;
  term_start: string;
  term_end: string | null;
  grace_seconds: number | null;
  effective_grace_seconds: number;
  default_grace_seconds: number;
  grace_ends_at: string | null;
  server_time: string;
  history: SubscriptionHistoryEntry[];
  entitlements_pushed?: boolean;
}

export type AttentionFlag =
  | "expiring_soon"
  | "in_grace"
  | "restricted"
  | "overdue_invoice"
  | "open_request"
  | "over_limit"
  | "near_limit";

export interface OrganizationListItem {
  id: string;
  subscription?: SubscriptionSummary | null;
  attention?: AttentionFlag[];
  name: string;
  code: string;
  type: OrganizationType;
  status: OrganizationStatus;
  provisioning_status: ProvisioningStatus;
  max_campuses: number;
  active_campuses: number;
  created_at: string;
  updated_at: string;
}

export interface CreateOrganizationPayload {
  name: string;
  code: string;
  type: OrganizationType;
  max_campuses: number;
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
  /** Needs the plan.update permission. */
  plan_id?: string;
}

export interface CreateOrganizationResponse {
  organization: OrganizationListItem;
  invitation: {
    id: string;
    email: string;
    role: string;
    email_queued: boolean;
  };
  /** null: no plan chosen; false: saved, but the institution app could not be reached yet. */
  entitlements_pushed?: boolean | null;
}

/** What the administrator step of a save did (present only when it ran). */
export interface AdminChangeOutcome {
  created: boolean;
  revoked: number;
  invited: boolean;
  email_queued: boolean;
}

export interface OrganizationDetail extends OrganizationListItem {
  admin_change?: AdminChangeOutcome;
  entitlements_pushed?: boolean;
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
  max_campuses?: number;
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
  /** Assign or change the plan (needs plan.update). */
  plan_id?: string;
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

export type AdminInvitationState = "pending" | "expired" | "accepted" | "suspended";

/** One organization administrator's invitation (never carries the link or token). */
export interface AdminInvitationItem {
  organization_id: string;
  organization_name: string;
  organization_code: string | null;
  user_id: string;
  full_name: string;
  email: string;
  state: AdminInvitationState;
  sent_at: string | null;
  expires_at: string | null;
  accepted_at: string | null;
}

export const listAdminInvitations = () =>
  getJson<AdminInvitationItem[]>("/organizations/invitations");

export const resendAdminInvitation = (orgId: string) =>
  send<{ email: string; email_sent: boolean; expires_at: string }>(
    "POST",
    `/organizations/${orgId}/invitation/resend`,
    {},
  );

export const revokeAdminInvitation = (orgId: string, userId: string) =>
  send<{ revoked: number }>("POST", `/organizations/${orgId}/invitation/revoke`, {
    user_id: userId,
  });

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

// ------------------------------------- plans ---------------------------------------------------

export type AfterGrace = "full" | "view_only" | "hidden";
export type PlanStatus = "active" | "archived";

export interface PlanListItem {
  id: string;
  code: string;
  name: string;
  description: string;
  status: PlanStatus;
  is_builtin: boolean;
  price_minor: number;
  currency: string;
  term_seconds: number | null;
  export_when_restricted: boolean;
  visible_to_institutions: boolean;
  purchase_method: PurchaseMethod;
  version: number;
  subscribers: number;
  feature_count: number;
  created_at: string;
  updated_at: string;
}

export type PurchaseMethod = "approval" | "self_serve" | "both";
export type PurchaseOverride = PurchaseMethod | "blocked";

export interface PlanFeature {
  key: string;
  name: string;
  description: string;
  portal: "staff" | "student" | "both";
  is_core: boolean;
  status: "available" | "coming_soon";
  included: boolean;
  staff_after_grace: AfterGrace;
  student_after_grace: AfterGrace;
}

export interface PlanLimit {
  key: string;
  name: string;
  unit: string;
  value: number | null;
}

export interface PlanDetail extends PlanListItem {
  features: PlanFeature[];
  limits: PlanLimit[];
}

export interface PlanInput {
  name: string;
  description: string;
  price_minor: number;
  currency: string;
  term_seconds: number | null;
  export_when_restricted: boolean;
  visible_to_institutions: boolean;
  purchase_method: PurchaseMethod;
  features: Array<{
    key: string;
    included: boolean;
    staff_after_grace: AfterGrace;
    student_after_grace: AfterGrace;
  }>;
  limits: Record<string, number | null>;
}

export const listPlans = (status?: PlanStatus) =>
  getJson<PlanListItem[]>(withQuery("/plans", { status }));
export const getPlan = (id: string) => getJson<PlanDetail>(`/plans/${id}`);
export const getPlanCatalog = () =>
  getJson<{
    features: Array<Omit<PlanFeature, "included" | "staff_after_grace" | "student_after_grace">>;
    limits: Array<Omit<PlanLimit, "value">>;
  }>("/plans/catalog");
export const createPlan = (input: PlanInput & { code: string }) =>
  send<PlanDetail>("POST", "/plans", input);
export const updatePlan = (id: string, input: PlanInput & { version: number }) =>
  send<PlanDetail>("PATCH", `/plans/${id}`, input);
export const archivePlan = (id: string, archived: boolean) =>
  send<PlanDetail>("POST", `/plans/${id}/archive`, { archived });
export const deletePlan = (id: string) => send<null>("DELETE", `/plans/${id}`);
export const applyPlan = (id: string) =>
  send<{ pushed: number; failed: number }>("POST", `/plans/${id}/apply`);

// ------------------------------------- audit management ----------------------------------------

export interface AuditEntry {
  id: string;
  occurred_at: string;
  action: string;
  resource_type: string;
  resource_id: string | null;
  organization_id: string | null;
  actor_user_id: string | null;
  actor_name: string | null;
  reason: string | null;
  before_values: Record<string, unknown> | null;
  after_values: Record<string, unknown> | null;
  request_id: string | null;
}

export const listAuditEvents = (params: QueryParams) =>
  getPage<AuditEntry>("/audit-events", params);
export const listAuditActions = () => getJson<string[]>("/audit-events/actions");
export const listAuditResourceTypes = () => getJson<string[]>("/audit-events/resource-types");

// The matching entries as a CSV file (newest first, capped by the server; `partial` says it was cut).
export function downloadAuditCsv(params: QueryParams): Promise<{ blob: Blob; partial: boolean }> {
  return withAccessToken(async (token) => {
    const response = await fetch(withQuery(`${BASE}/audit-events/export`, params), auth(token));
    if (response.status === 401) {
      throw new ApiError(401, "NOT_AUTHENTICATED", "Authentication required");
    }
    if (!response.ok) {
      throw new ApiError(response.status, "EXPORT_FAILED", "The export could not be created");
    }
    return {
      blob: await response.blob(),
      partial: response.headers.get("X-Export-Partial") === "true",
    };
  });
}

// ------------------------------------- subscription lifecycle ----------------------------------

export type LimitStatus = "unlimited" | "ok" | "near" | "at_limit" | "over";

export interface InstitutionOverview {
  subscription: SubscriptionDetail;
  attention: AttentionFlag[];
  usage: {
    available: boolean;
    items: {
      key: string;
      name: string;
      unit: string;
      value: number | null;
      used: number;
      percent: number | null;
      status: LimitStatus;
    }[];
    activity: {
      active_students: number;
      active_staff: number;
      last_staff_login_at: string | null;
    } | null;
  };
  shadow: {
    available: boolean;
    mode: string | null;
    items: { key: string; count: number; last_at: string | null }[];
  };
  invoices: {
    open_count: number;
    overdue_count: number;
    outstanding: { currency: string; minor: number }[];
    last_paid_at: string | null;
    recent: InvoiceSummary[];
  };
  requests: PlanRequest[];
  pending_request: PlanRequest | null;
  reminders: { stage: string; term_end: string; sent_at: string }[];
}

export const getInstitutionOverview = (orgId: string) =>
  getJson<InstitutionOverview>(`/organizations/${orgId}/overview`);

const subscriptionPath = (orgId: string) => `/organizations/${orgId}/subscription`;
export const getSubscription = (orgId: string) =>
  getJson<SubscriptionDetail>(subscriptionPath(orgId));
export const renewSubscription = (orgId: string, input: { from_now: boolean; reason?: string }) =>
  send<SubscriptionDetail>("POST", `${subscriptionPath(orgId)}/renew`, input);
export const extendSubscription = (orgId: string, input: { seconds: number; reason: string }) =>
  send<SubscriptionDetail>("POST", `${subscriptionPath(orgId)}/extend`, input);
export const setSubscriptionGrace = (orgId: string, seconds: number | null) =>
  send<SubscriptionDetail>("PUT", `${subscriptionPath(orgId)}/grace`, { seconds });
export const changeSubscriptionStatus = (
  orgId: string,
  action: "suspend" | "cancel" | "reactivate",
  reason: string,
) => send<SubscriptionDetail>("POST", `${subscriptionPath(orgId)}/${action}`, { reason });
export const setSubscriptionEnforcement = (orgId: string, mode: "report_only" | "enforce") =>
  send<SubscriptionDetail>("PUT", `${subscriptionPath(orgId)}/enforcement`, { mode });
export const getBillingSettings = () =>
  getJson<{ default_grace_seconds: number }>("/billing-settings");
export const setDefaultGrace = (seconds: number) =>
  send<{ default_grace_seconds: number; affected: number; pushed: number }>(
    "PUT",
    "/billing-settings",
    { default_grace_seconds: seconds },
  );

// ------------------------------------- plan requests -------------------------------------------
export type PlanRequestStatus =
  "pending" | "awaiting_payment" | "approved" | "rejected" | "cancelled";

export interface PlanRequest {
  id: string;
  organization_id: string;
  organization_name: string | null;
  kind: "renew" | "change";
  status: PlanRequestStatus;
  note: string | null;
  plan_id: string;
  plan_code: string;
  plan_name: string;
  plan_price_minor?: number;
  plan_currency?: string;
  current_plan_code: string | null;
  current_plan_name: string | null;
  requested_by_name: string;
  requested_by_email: string;
  requested_at: string;
  decided_at: string | null;
  decision_reason: string | null;
  invoice_id: string | null;
  invoice_number: string | null;
  /** "self_serve" = the institution bought it online; no one at the provider approved it. */
  source?: "request" | "self_serve";
  email_sent?: boolean;
  invoice_failed?: boolean;
}

export const listPlanRequests = (status?: PlanRequestStatus) =>
  getJson<PlanRequest[]>(withQuery("/plan-requests", { status }));
export const getPendingPlanRequestCount = () =>
  getJson<{ pending: number }>("/plan-requests/pending-count");
export const approvePlanRequest = (
  id: string,
  input: { from_now: boolean; hold_until_paid?: boolean; reason?: string },
) => send<PlanRequest>("POST", `/plan-requests/${id}/approve`, input);
export const retryApplyPlanRequest = (id: string) =>
  send<PlanRequest>("POST", `/plan-requests/${id}/retry-apply`);
export const rejectPlanRequest = (id: string, reason: string) =>
  send<PlanRequest>("POST", `/plan-requests/${id}/reject`, { reason });

// ------------------------------------- billing: invoices and payments --------------------------
export type InvoiceStatus = "draft" | "issued" | "paid" | "overdue" | "void";
export const PAYMENT_METHODS = [
  { value: "bank_transfer", label: "Bank transfer" },
  { value: "cheque", label: "Cheque" },
  { value: "cash", label: "Cash" },
  { value: "card", label: "Card" },
  { value: "upi", label: "UPI" },
  { value: "other", label: "Other" },
] as const;

export interface InvoiceSummary {
  id: string;
  number: string | null;
  organization_id: string;
  organization_name?: string | null;
  status: InvoiceStatus;
  stored_status: Exclude<InvoiceStatus, "overdue">;
  plan_name: string | null;
  request_id: string | null;
  currency: string;
  subtotal_minor: number;
  tax_minor: number;
  total_minor: number;
  paid_minor: number;
  outstanding_minor: number;
  issued_at: string | null;
  due_at: string | null;
  paid_at: string | null;
  period_start: string | null;
  period_end: string | null;
  created_at: string;
}

export interface InvoiceLine {
  id?: string;
  description: string;
  quantity: number;
  unit_minor: number;
  amount_minor?: number;
}
export interface InvoiceTax {
  id?: string;
  name: string;
  rate_bp: number;
  amount_minor?: number;
}
export interface InvoicePayment {
  id: string;
  amount_minor: number;
  paid_on: string;
  method: string;
  reference: string | null;
  note: string | null;
  reverses_payment_id: string | null;
  reversed: boolean;
  recorded_at: string;
}
export interface InvoiceDetail extends InvoiceSummary {
  bill_to: string | null;
  notes: string | null;
  void_reason: string | null;
  voided_at: string | null;
  company: Array<{ section: "company" | "payment" | "footer"; label: string; value: string }>;
  lines: InvoiceLine[];
  taxes: InvoiceTax[];
  payments: InvoicePayment[];
}

export interface BillingSettings {
  invoice_prefix: string;
  due_days: number;
  hold_default: boolean;
  currency: string;
  fields: Array<{
    section: "company" | "payment" | "footer";
    label: string;
    value: string;
    show_on_invoice: boolean;
  }>;
  taxes: Array<{ name: string; rate_bp: number; is_default: boolean }>;
}

export interface InvoiceInput {
  organization_id: string;
  plan_id?: string | null;
  lines?: InvoiceLine[] | null;
  taxes?: InvoiceTax[] | null;
  bill_to?: string | null;
  notes?: string | null;
  currency?: string | null;
  period_start?: string | null;
  period_end?: string | null;
  issue?: boolean;
}

export const getBillingConfig = () => getJson<BillingSettings>("/billing/settings");
export const saveBillingConfig = (input: BillingSettings) =>
  send<BillingSettings>("PUT", "/billing/settings", input);
export interface PaymentGatewaySettings {
  mode: "test" | "live";
  enabled: boolean;
  key_id: string | null;
  key_secret_set: boolean;
  webhook_secret_set: boolean;
  currencies: string[];
  block_when_overdue: boolean;
  encryption_available: boolean;
  updated_at: string | null;
}
export interface PaymentGatewayInput {
  mode: "test" | "live";
  enabled: boolean;
  key_id: string | null;
  key_secret: string | null; // blank keeps the stored secret
  webhook_secret: string | null;
  currencies: string[];
  block_when_overdue: boolean;
}
export const getPaymentGateway = () => getJson<PaymentGatewaySettings>("/billing/payment-gateway");
export const savePaymentGateway = (input: PaymentGatewayInput) =>
  send<PaymentGatewaySettings>("PUT", "/billing/payment-gateway", input);
export const testPaymentGateway = () =>
  send<{ ok: boolean }>("POST", "/billing/payment-gateway/test", {});
export interface ReconciliationItem {
  code: string;
  severity: "action" | "info";
  message: string;
  payment_id: string | null;
  order_id: string | null;
  currency: string | null;
  gateway_amount_minor: number | null;
  gateway_refunded_minor: number | null;
  console_amount_minor: number | null;
  organization_id: string | null;
  invoice_number: string | null;
}
export interface Reconciliation {
  days: number;
  mode: "test" | "live";
  gateway_payments_seen: number;
  truncated: boolean;
  matched: number;
  needs_action: number;
  items: ReconciliationItem[];
}
export interface PaymentHold {
  organization_id: string;
  organization_name: string | null;
  seconds_left: number;
}
export const getPaymentHolds = () => getJson<PaymentHold[]>("/billing/payment-holds");
export const clearPaymentHold = (organizationId: string) =>
  send<{ cleared: boolean }>("DELETE", `/billing/payment-holds/${organizationId}`);
export interface WebhookHealth {
  status: "ok" | "unused" | "never" | "missing";
  last_received_at: string | null;
  received_24h: number;
  rescued_24h: number;
}
export interface OnlineOrder {
  order_id: string;
  organization_id: string;
  organization_name: string | null;
  title: string;
  amount_minor: number;
  currency: string;
  status: string;
  created_at: string;
  expires_at: string;
}
export const getOnlinePayments = () =>
  getJson<{ webhook: WebhookHealth; orders: OnlineOrder[] }>("/billing/online-payments");
export const checkOnlinePayment = (orderId: string) =>
  send<{ settled: boolean }>("POST", `/billing/online-payments/${orderId}/check`, {});
export const cancelOnlinePayment = (orderId: string) =>
  send<{ state: string }>("POST", `/billing/online-payments/${orderId}/cancel`, {});
export const getOnlinePaymentTimeline = (orderId: string) =>
  getJson<{ at: string; label: string }[]>(`/billing/online-payments/${orderId}/timeline`);
export const getReconciliation = (days: number) =>
  getJson<Reconciliation>(`/billing/reconciliation?days=${days}`);
export const listInvoices = (params: { status?: InvoiceStatus; organization_id?: string } = {}) =>
  getJson<InvoiceSummary[]>(withQuery("/invoices", params));
export const getInvoice = (id: string) => getJson<InvoiceDetail>(`/invoices/${id}`);
export const createInvoice = (input: InvoiceInput) =>
  send<InvoiceDetail>("POST", "/invoices", input);
export const updateInvoiceDraft = (
  id: string,
  input: {
    lines: InvoiceLine[];
    taxes: InvoiceTax[];
    bill_to?: string | null;
    notes?: string | null;
    period_start?: string | null;
    period_end?: string | null;
  },
) => send<InvoiceDetail>("PUT", `/invoices/${id}`, input);
export const issueInvoice = (id: string) => send<InvoiceDetail>("POST", `/invoices/${id}/issue`);
export const voidInvoice = (id: string, reason: string) =>
  send<InvoiceDetail>("POST", `/invoices/${id}/void`, { reason });
export const recordPayment = (
  id: string,
  input: {
    amount_minor: number;
    paid_on: string;
    method: string;
    reference?: string | null;
    note?: string | null;
  },
) => send<InvoiceDetail>("POST", `/invoices/${id}/payments`, input);
export const reversePayment = (id: string, paymentId: string, reason: string) =>
  send<InvoiceDetail>("POST", `/invoices/${id}/payments/${paymentId}/reverse`, { reason });

export const getPurchasePolicy = (orgId: string) =>
  getJson<{ organization_id: string; purchase_method: PurchaseOverride | null }>(
    `/billing/purchase-policy/${orgId}`,
  );
export const savePurchasePolicy = (orgId: string, purchase_method: PurchaseOverride | null) =>
  send<{ organization_id: string; purchase_method: PurchaseOverride | null }>(
    "PUT",
    `/billing/purchase-policy/${orgId}`,
    { purchase_method },
  );

export const getPlanRequestImpact = (id: string) =>
  getJson<{ available: boolean; shortfalls: { label: string; used: number; allowed: number }[] }>(
    `/plan-requests/${id}/impact`,
  );

// ------------------------------------- license management --------------------------------------

export type LicenseStatus = "active" | "in_grace" | "restricted" | "suspended";

export interface LicenseListItem {
  organization_id: string;
  organization_name: string | null;
  license_key: string;
  license_key_masked: string;
  status: LicenseStatus;
  plan_code: string;
  plan_name: string;
  term_end: string | null;
  grace_end: string | null;
  days_left?: number | null;
  issued_at: string;
}

export interface LicensePage {
  items: LicenseListItem[];
  total: number;
  page: number;
  page_size: number;
}

export interface LicenseOverride {
  id: string;
  kind: "limit" | "feature";
  key: string;
  mode: "add" | "set" | "unlimited" | "enable";
  value: number | null;
  reason: string;
  expires_at: string | null;
  created_at: string;
  revoked_at: string | null;
  status: "awaiting_payment" | "active" | "revoked" | "expired";
  invoice_id: string | null;
  activation_mode: "hold_until_paid" | "immediate" | null;
  revoke_reason: string | null;
  invoice: {
    id: string;
    number: string | null;
    status: string;
    currency: string;
    total_minor: number;
    due_at: string | null;
  } | null;
}

export interface LicenseLimit {
  key: string;
  name: string;
  unit: string;
  plan_value: number | null;
  value: number | null;
  overridden: boolean;
}

export interface LicenseModule {
  key: string;
  name: string;
  coming_soon: boolean;
  included: boolean;
  by_override: boolean;
  staff_after_grace: string;
  student_after_grace: string;
}

export interface LicenseDetail {
  organization_id: string;
  license_key: string;
  key_version: number;
  status: LicenseStatus;
  license_status: "active" | "suspended";
  issued_reason: string;
  issued_at: string;
  suspended_at: string | null;
  suspend_reason: string | null;
  domain_binding: string | null;
  plan: {
    plan_code: string;
    plan_name: string;
    term_start: string;
    term_end: string | null;
    grace_seconds: number;
    grace_ends_at: string | null;
    subscription_status: string;
    state: string;
    server_time: string;
  } | null;
  overrides: LicenseOverride[];
  limits: LicenseLimit[];
  modules: LicenseModule[];
  entitlements_pushed?: boolean;
}

export interface LicenseUsageItem {
  key: string;
  name: string;
  unit: string;
  value: number | null;
  plan_value: number | null;
  used: number;
  percent: number | null;
  status: LimitStatus;
}

export interface LicenseUsage {
  available: boolean;
  items: LicenseUsageItem[];
  activity: {
    active_students: number;
    active_staff: number;
    last_staff_login_at: string | null;
  } | null;
}

export interface LicenseEvent {
  id: string;
  event_type: string;
  system: boolean;
  actor_user_id: string | null;
  from_plan_code: string | null;
  to_plan_code: string | null;
  before: Record<string, unknown> | null;
  after: Record<string, unknown> | null;
  reason: string | null;
  created_at: string;
}

export interface LicenseExport {
  token: string;
  algorithm: string;
  claims: Record<string, unknown>;
}

export interface OverrideInput {
  kind: "limit" | "feature";
  key: string;
  mode: "add" | "set" | "unlimited" | "enable";
  value?: number | null;
  reason: string;
  expires_at?: string | null;
  // Paid override: only for a limit "add" or a module "enable".
  amount_minor?: number;
  activation_mode?: "hold_until_paid" | "immediate";
  due_days?: number;
  description?: string;
  apply_tax?: boolean;
}

const licensePath = (orgId: string) => `/licenses/${orgId}`;

export const listLicenses = (params: QueryParams) =>
  getJson<LicensePage>(withQuery("/licenses", params));
export const getLicense = (orgId: string) => getJson<LicenseDetail>(licensePath(orgId));
export const getLicenseUsage = (orgId: string) =>
  getJson<LicenseUsage>(`${licensePath(orgId)}/usage`);
export const getLicenseEvents = (orgId: string) =>
  getJson<LicenseEvent[]>(`${licensePath(orgId)}/events`);
export const suspendLicense = (orgId: string, reason: string) =>
  send<LicenseDetail>("POST", `${licensePath(orgId)}/suspend`, { reason });
export const reactivateLicense = (orgId: string, reason: string) =>
  send<LicenseDetail>("POST", `${licensePath(orgId)}/reactivate`, { reason });
export const regenerateLicenseKey = (orgId: string, reason: string) =>
  send<LicenseDetail>("POST", `${licensePath(orgId)}/regenerate-key`, { reason, confirm: true });
export const addLicenseOverride = (orgId: string, input: OverrideInput, idempotencyKey: string) =>
  send<LicenseDetail>("POST", `${licensePath(orgId)}/overrides`, input, { idempotencyKey });
export const reapplyLicenseOverride = (orgId: string, overrideId: string) =>
  send<LicenseDetail>("POST", `${licensePath(orgId)}/overrides/${overrideId}/reapply`);
export const revokeLicenseOverride = (orgId: string, overrideId: string) =>
  send<LicenseDetail>("DELETE", `${licensePath(orgId)}/overrides/${overrideId}`);
export const setLicenseDomain = (orgId: string, domain: string | null) =>
  send<LicenseDetail>("PUT", `${licensePath(orgId)}/domain`, { domain });
export const exportLicense = (orgId: string) =>
  getJson<LicenseExport>(`${licensePath(orgId)}/export`);
export const getLicensePublicKey = () =>
  getJson<{ algorithm: string; public_key_pem: string }>("/license-public-key");

// The history as a CSV file.
export function downloadLicenseEventsCsv(orgId: string): Promise<Blob> {
  return withAccessToken(async (token) => {
    const response = await fetch(`${BASE}${licensePath(orgId)}/events/export`, auth(token));
    if (!response.ok) {
      throw new ApiError(response.status, "EXPORT_FAILED", "The export could not be created");
    }
    return response.blob();
  });
}

// ------------------------------------- usage & analytics ---------------------------------------

export type AnalyticsRange = "all" | "7d" | "30d" | "90d" | "1y";
export const ANALYTICS_RANGES: readonly AnalyticsRange[] = ["all", "7d", "30d", "90d", "1y"];

// `change` is the % against the previous period; null when there is nothing to compare (All Time).
export interface AnalyticsKpi {
  value: number;
  change: number | null;
}
export interface AnalyticsRevenueKpi {
  currency: string;
  value_minor: number;
  change: number | null;
}
export interface AnalyticsCapacityItem {
  id: string;
  name: string;
  percent: number;
  limit_key: string | null;
  limit_name: string | null;
  status: LimitStatus;
}
export interface AnalyticsOrgRow {
  id: string;
  name: string;
  code: string;
  plan_name: string;
  plan_status: "active" | "in_grace" | "restricted" | "suspended";
  usage_percent: number | null;
  usage_status: LimitStatus;
  usage_limit_key: string | null;
  usage_limit_name: string | null;
  campuses: number;
  students: number;
  staff: number;
  courses: number;
  storage_gb: number;
}
export interface PlatformAnalytics {
  range: AnalyticsRange;
  bucket: "day" | "week" | "month";
  buckets: string[];
  windowed: boolean;
  kpis: {
    organizations: AnalyticsKpi;
    campuses: AnalyticsKpi;
    active_licenses: AnalyticsKpi;
    students: AnalyticsKpi;
    courses: AnalyticsKpi;
    staff: AnalyticsKpi;
    storage_gb: AnalyticsKpi;
    revenue: AnalyticsRevenueKpi[];
  };
  charts: {
    revenue: { currencies: string[]; series: Record<string, number[]> };
    new_organizations: number[];
    students: number[];
    staff: number[];
  };
  capacity: { top: AnalyticsCapacityItem[]; near: AnalyticsCapacityItem[] };
  organizations: AnalyticsOrgRow[];
}

export const getPlatformAnalytics = (range: AnalyticsRange) =>
  getJson<PlatformAnalytics>(withQuery("/analytics", { range }));

// The organizations table for the range as a CSV file.
export function downloadAnalyticsCsv(range: AnalyticsRange): Promise<Blob> {
  return withAccessToken(async (token) => {
    const response = await fetch(withQuery(`${BASE}/analytics/export`, { range }), auth(token));
    if (!response.ok) {
      throw new ApiError(response.status, "EXPORT_FAILED", "The export could not be created");
    }
    return response.blob();
  });
}

export interface OrganizationAnalytics {
  range: AnalyticsRange;
  bucket: "day" | "week" | "month";
  buckets: string[];
  organization: { id: string; name: string; code: string };
  plan: {
    plan_name: string | null;
    plan_code: string | null;
    state: "active" | "grace" | "restricted" | null;
    plan_start: string | null;
    plan_end: string | null;
    grace_start: string | null;
    grace_end: string | null;
  };
  license: {
    status: "active" | "in_grace" | "restricted" | "suspended" | null;
    key_masked: string | null;
    // Only present for a caller who also holds `license.view`.
    key: string | null;
  };
  admin_contact: { name: string | null; email: string | null; phone: string | null };
  modules: {
    enabled: { key: string; name: string }[];
    locked: { key: string; name: string }[];
    enabled_count: number;
    total_count: number;
  };
  usage: {
    key: string;
    name: string;
    unit: string | null;
    used: number;
    limit: number | null;
    percent: number | null;
    status: LimitStatus;
  }[];
  breakdown: { students: number; faculty: number; trainers: number; other_staff: number };
  total_active_users: number;
  last_staff_login_at: string | null;
  charts: {
    students: number[];
    staff: number[];
    logins: number[];
    revenue: { currencies: string[]; series: Record<string, number[]> };
  };
  kpis: Record<
    "campuses" | "students" | "staff" | "courses" | "storage_gb",
    { value: number; change: number | null }
  >;
  revenue: { currency: string; value_minor: number; change: number | null }[];
}

export const getOrganizationAnalytics = (orgId: string, range: AnalyticsRange) =>
  getJson<OrganizationAnalytics>(withQuery(`/analytics/${orgId}`, { range }));

export function downloadOrganizationAnalyticsCsv(
  orgId: string,
  range: AnalyticsRange,
): Promise<Blob> {
  return withAccessToken(async (token) => {
    const response = await fetch(
      withQuery(`${BASE}/analytics/${orgId}/export`, { range }),
      auth(token),
    );
    if (!response.ok) {
      throw new ApiError(response.status, "EXPORT_FAILED", "The export could not be created");
    }
    return response.blob();
  });
}
