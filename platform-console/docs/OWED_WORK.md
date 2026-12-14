# Owed work (deferred on purpose, NOT dropped)

Phase 2 was re-sequenced to reach a working Super Admin login quickly: Step 2 (auth core), then a
thin vertical slice (A: platform invitation accept, B: platform principal, C: bootstrap command,
D: login/accept/landing pages). Everything below was deferred by decision, not forgotten.

**Gate: all of this must be finished before ANY tenant route exists.** A tenant
route needs the tenant context (Step 4), permissions (Step 3) and rate limiting (Step 6); building
one earlier would put tenant data behind a layer that is not finished.

## Done so far (Phase 2, Phase 3 & Phase 4)
- Phase 2: auth core, platform principal, bootstrap command, tenant context dependency, RBAC/ABAC engine, invitations with background email worker, rate limits, and idempotency.
- Phase 3 (Platform Shell): COMPLETED (router, 18-module navigation shell, Platform Users module 10, Roles and Permissions module 11, Notification Management module 14 SMTP settings, and Dashboard module 1 with worker heartbeat). Migrations 0011 and 0012 applied.
- Phase 4 (Organization & Customer Management): Slices 1–3 COMPLETED. Migrations 0013 and 0014 applied.
  - Backend: Module 2 organizations CRUD, `customer_profiles` platform CRM table, column-level security on `organizations` table for `agnohire_app` (ADR-0043), `customer_profiles` platform isolation (ADR-0044), atomic creation, hard delete, successor admin transfer, immediate deprovisioning, audit privacy (ADR-0042).
  - Frontend: Organizations list with server-side table, Create Organization 7-section form with `Idempotency-Key`, Organization Details tabbed view (Overview, Legal & Address, Contacts & Billing, Workspaces, Customer CRM), Edit Organization profile page with version check, password visibility toggle on login/reset forms, and forgot password OTP reset modal.

## Step 3: RBAC / ABAC engine: DONE (ADR-0031)
- Built: pure `policy.evaluate`, the live grant loader, `require_platform_permission`, platform
  role grant/suspend/restore/revoke with audit, `permissions` on `/platform/auth/me`.
- Still owed from this step: the TENANT permission gate (needs Step 4's workspace context) and
  `permissions` on the tenant `/auth/me`; denied-access audit events (Step 6); tenant role and
  permission management endpoints (Phase 5). Policy simulation is deferred to Phase 5.

## Step 4: Tenant context dependency: DONE (ADR-0032)
- Built: `WorkspaceAccessDep`, uniform 403, identical statement sequence per outcome, the tenant
  `require_permission` / `authorize` gate, `GET /workspaces/{id}/access`, pins (only the dependency
  builds a workspace context; no role names in app code), the A1/A2/B1/multi/org-only matrix, state
  and override tests over real HTTP.
- Still owed from this step: denied-access audit events (Step 6); an organization-level context
  (Phase 5, ADR-0027); `provisioning_status` gating.

## Step 5: Invitations, email, worker: DONE (ADR-0034, ADR-0035, ADR-0039, ADR-0041)
- Built: platform and workspace invitation management, all-scope accept, the existing-account
  path, resend/revoke, the Redis queue and worker, tenant-aware job validation, the invitation email
  job, SMTP sender, Mailpit and worker compose services, platform escalation rules and platform
  rate limits (ADR-0039), and email delivery settings in Notification Management (ADR-0041).
- Still owed: organization-admin management routes on the TENANT surface (Phase 5, ADR-0027);
  tenant sign-in and accept pages in the frontend (the accept page still sends everyone to the
  Super Admin sign-in); a transactional outbox instead of post-commit enqueue; a worker lease so more
  than one worker can run; cleanup of expired invitations, tokens and dead jobs.

## Step 6: Rate limiting, idempotency, audit: DONE (ADR-0033, ADR-0039)
- Built: Redis limits on login (IP + account), refresh/logout, invitation preview/accept, platform
  routes via `require_platform_permission` / `limit_platform` (ADR-0039), and per
  organization/workspace/user on tenant routes; fail-closed for auth and platform writes, fail-open
  for tenant and platform reads; the idempotency module; flood-protected `auth.access_denied` and
  `invitation.accept_failed` events; a Redis service in CI and `backend-test`.
- Still owed: trusted-proxy client IPs (limits and audit use the direct peer address), audit retention/cleanup.

## Notification Management, email delivery settings: DONE (ADR-0041)
- Built: the `/notifications` page (host, port, security, username, write-only password, sender
  address, provider presets, status line, send test email, revert to the server's settings), migration
  0012, encrypted password storage, portal-over-environment resolution per job, target limits, audit.
- Still owed: Microsoft OAuth2 (XOAUTH2) for tenants that disabled SMTP AUTH; email templates and
  delivery logs (shown as "coming later"); a bounce/complaint handling path; a way to rotate the
  encryption key from the portal (today: add the new key first in the environment, resave the password,
  then drop the old key); closing the DNS-rebinding gap by connecting to the checked IP address.

## Other recorded gaps
- Tenant sign-in, tenant accept, and organization admin holding page owed to Phase 4 (Option C).
- Workspace and Institution Management (Modules 3 & 4) owed to Phase 5.
- Password reset via email OTP built; TOTP MFA for platform accounts remaining before real customers.
- Policy simulation owed to Phase 5.
- Cleanup job for expired sessions, refresh tokens and invitations.
- Tenant `/auth/me` returns identity and membership ids only (permissions are per workspace; Step 4).
- Trusted-proxy handling for client IPs (currently the direct peer address only).
- Transactional outbox for email instead of post-commit enqueue (recorded improvement). When Redis is
  unreachable during organization creation, post-commit enqueue fails: the failure is audited as
  `invitation.delivery_failed`, the API response returns `email_queued: false`, and the invitation remains
  resendable.
- Slice 3 frontend scope: The Create Organization form must detect `email_queued: false` in the creation
  response and display a warning banner indicating the admin invitation email could not be enqueued immediately,
  prompting the administrator to use the Resend action.
- Phase 5 privilege escalation note: The `organization_admin` role instantiated upon organization creation
  has `is_system = false` and carries `organization.configure`. In Phase 5 (Workspace & Tenant RBAC Boundary),
  mechanisms must be established to prevent tenant administrators from self-escalating permissions, modifying the
  instantiated organization administrator role definition, or circumventing tenant authorization limits.
