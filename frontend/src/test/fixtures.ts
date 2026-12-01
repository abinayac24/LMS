// Realistic API payloads for the platform administration pages.
import type {
  AuthorizationEvent,
  Invitation,
  Permission,
  PlatformRole,
  PlatformRoleDetail,
  PlatformSession,
  PlatformUser,
  PlatformUserDetail,
  RoleAssignment,
} from "@/api/platform";

export const ME_ID = "user-1"; // the signed-in Super Admin (see ME in test/api.ts)

export function assignment(overrides: Partial<RoleAssignment> = {}): RoleAssignment {
  return {
    assignment_id: "assign-1",
    role_id: "role-owner",
    code: "platform_owner",
    name: "Platform Owner",
    status: "ACTIVE",
    expires_at: null,
    ...overrides,
  };
}

export function user(overrides: Partial<PlatformUser> = {}): PlatformUser {
  return {
    id: "user-2",
    email: "bea@example.test",
    full_name: "Bea Admin",
    status: "ACTIVE",
    created_at: "2026-01-02T10:00:00Z",
    roles: [
      assignment({ assignment_id: "assign-2", role_id: "role-auditor", name: "Platform Auditor" }),
    ],
    ...overrides,
  };
}

export function userDetail(overrides: Partial<PlatformUserDetail> = {}): PlatformUserDetail {
  return {
    ...user(),
    effective_permissions: ["audit_event.view_all", "user.view_all"],
    ...overrides,
  };
}

export function role(overrides: Partial<PlatformRole> = {}): PlatformRole {
  return {
    id: "role-auditor",
    code: "platform_auditor",
    name: "Platform Auditor",
    description: null,
    is_system: true,
    permission_count: 8,
    active_assignment_count: 1,
    created_at: "2026-01-01T00:00:00Z",
    updated_at: "2026-01-01T00:00:00Z",
    version: 1,
    ...overrides,
  };
}

export const ROLES = [
  role({ id: "role-owner", code: "platform_owner", name: "Platform Owner", permission_count: 69 }),
  role(),
  role({ id: "role-desk", code: "support_desk", name: "Support Desk", is_system: false }),
];

export function invitation(overrides: Partial<Invitation> = {}): Invitation {
  return {
    id: "inv-1",
    scope: "platform",
    organization_id: null,
    workspace_id: null,
    email: "new.person@example.test",
    role_id: "role-auditor",
    status: "PENDING",
    expires_at: "2099-01-01T00:00:00Z",
    last_sent_at: "2026-02-01T10:00:00Z",
    resend_count: 0,
    created_at: "2026-02-01T10:00:00Z",
    ...overrides,
  };
}

export function session(overrides: Partial<PlatformSession> = {}): PlatformSession {
  return {
    id: "sess-1",
    created_at: "2026-03-01T10:00:00Z",
    last_used_at: "2026-03-01T11:00:00Z",
    expires_at: "2026-03-15T10:00:00Z",
    revoked_at: null,
    revoked_reason: null,
    device: "Firefox on Windows",
    active: true,
    ...overrides,
  };
}

export function roleDetail(overrides: Partial<PlatformRoleDetail> = {}): PlatformRoleDetail {
  return {
    ...role({ id: "role-desk", code: "support_desk", name: "Support Desk", is_system: false }),
    description: "Answers staff questions",
    permissions: ["user.view_all", "role.view_all"],
    ...overrides,
  };
}

export const CATALOG: Permission[] = [
  { id: "p1", code: "role.view_all", description: "", resource: "role", action: "view_all" },
  { id: "p2", code: "role.create", description: "", resource: "role", action: "create" },
  { id: "p3", code: "user.view_all", description: "", resource: "user", action: "view_all" },
  { id: "p4", code: "user.update", description: "", resource: "user", action: "update" },
];

export function historyEvent(overrides: Partial<AuthorizationEvent> = {}): AuthorizationEvent {
  return {
    id: "evt-1",
    occurred_at: "2026-04-01T09:30:00Z",
    action: "role.permission_added",
    resource_type: "role",
    resource_id: "role-desk",
    actor_user_id: ME_ID,
    actor_name: "Ada Admin",
    reason: null,
    before_values: null,
    after_values: { scope: "platform", permission: "user.view_all" },
    request_id: "req-abc12345",
    ...overrides,
  };
}
