# AgnoHire LMS - Project State
Last verified: 2026-11-19 (Phase 4 verification)

## 1. What Exists & Is Built

### Backend (`/api/v1/`)
- **Foundation & Database Roles (Phases 0–1):** 4 non-superuser database roles (`agnohire_migrator`, `agnohire_app`, `agnohire_platform`, `agnohire_auth`). Alembic migrations `0001` through `0014` applied. RLS enabled and forced on all tables.
- **Authentication & Security (Phase 2):** Argon2id password hashing, short-lived HS256 access JWTs (audience separated: `tenant` vs `platform`), rotating refresh tokens stored hashed in httpOnly cookies, HMAC-derived invitation tokens, forgot password with 6-digit CSPRNG OTP (10m TTL, 30s cooldown).
- **Tenant Context & RBAC/ABAC:** `WorkspaceAccessDep` verifying workspace membership and active organization/workspace state. Pure policy evaluation (`policy.evaluate`), live grant loading.
- **Platform Management (Phase 3):**
  - Dashboard aggregates (`GET /platform/dashboard/summary`) and health (`GET /platform/dashboard/health`) with background worker heartbeat key (`worker:heartbeat`, 30s TTL).
  - Platform Users (Module 10) with session privacy (no IP/AMR exposed) and session revocation.
  - Roles & Permissions (Module 11) with system role protection triggers and Full-Authority invariant (`409 LAST_FULL_AUTHORITY`).
  - Notification Management (Module 14) SMTP settings with Fernet-encrypted password storage.
- **Organization & Customer Management (Phase 4):**
  - Super Admin Organization Management (Module 2) APIs: atomic creation (organization, `customer_profiles`, org admin role, initial admin invite), server-side pagination, search, status filters, suspend/activate with reasons, successor admin transfer, immediate admin deprovisioning, and hard deletion.
  - Customer Management (Module 5) APIs: platform-only `customer_profiles` table (`GET`/`PATCH /platform/organizations/{id}/crm`) with forced RLS and zero tenant role access (ADR-0044).
  - Column-level database grants restricting `agnohire_app` to 16 safe operational columns on `organizations`, excluding 28 commercial/billing columns (ADR-0043).
  - Audit privacy strictly enforced: contact names, emails, phones, and tax details are never written to audit event values (ADR-0042).

### Frontend (`frontend/src`)
- **Shell & Navigation:** React 19 + `react-router` 7 data router, sidebar layout with Arctic design tokens, permission-aware navigation.
- **Functional Modules:**
  - Dashboard (`/dashboard`)
  - Platform Users (`/platform-users`)
  - Roles & Permissions (`/roles`)
  - Notification Management (`/notifications`)
  - Organizations (`/organizations`): List with server-side paging/filtering/sorting, Create Organization 7-section form with dirty blocker and `Idempotency-Key`, Organization Details with Overview / Legal & Address / Contacts & Billing / Workspaces / Customer CRM tabs, and Edit Profile page with optimistic concurrency (`409 VERSION_CONFLICT`).
  - Login (`/login`) with inline password visibility toggle and forgot password OTP reset modal.
  - Invitation Acceptance (`/accept-invitation`).
- **Shared Components:** `DataTable`, `ConfirmDialog`, `Field`, `FormSection`, `KpiCard`, `StatusBadge`, `States`, `Notifications`, `PageHeader`, `PermissionGate`, `PasswordInput`.
- **Placeholders:** Remaining 13 module routes display consistent placeholder screens gated on held permissions.

---

## 2. What Is Verified

- **Database Migrations:** Applied to `0014 (head)`.
- **RLS Coverage:** `check_rls_coverage.py` passed with 20 tables and 4 restricted roles verified.
- **Backend Quality:**
  - `ruff check backend` passed with 0 errors across all files.
  - `python -m py_compile` passed on all backend modules and tests.
- **Frontend Quality:**
  - `npm run lint` passed with 0 errors.
  - `npx prettier --check src` passed across all source files.
  - `npm run typecheck` passed with 0 errors.

---

## 3. Known Risks & Technical Debt

1. **Slow Frontend Test in `NotificationsPage.test.tsx`:**
   - Under heavy full-suite execution with 19 concurrent jsdom environments, `saves a first configuration, trimmed, with no version, and shows the result` can brush against the 5,000ms test runner timeout (runs in ~2.4s in isolation). An investigation into jsdom teardown and form event latency is planned.
2. **Direct Peer IP for Rate Limiting & Audit:**
   - Client IP resolution uses the direct socket peer address. Forwarded headers (`X-Forwarded-For`) are intentionally ignored until a trusted reverse proxy configuration is defined. The API must remain bound to localhost in non-containerized setups.
3. **Post-Commit Enqueue for Worker Jobs:**
   - Background emails are enqueued directly to Redis post-database-commit. An outbox pattern will replace this in future hardening.
4. **Single Worker Instance Cap:**
   - Run only ONE worker container until a distributed worker lease scheme is implemented.

---

## 4. Open Items & Gates Before Real Customers

- **MFA (TOTP) and Password Reset:** Must be implemented before onboarding real customer accounts.
- **Tenant Sign-In & Accept Pages:** Required before customer admins receive live invitations.
- **Organization-Admin Tenant Routes (Phase 5):** Organization tenant context and tenant routes under `/api/v1/organizations/{organization_id}/...` deferred to Phase 5 per ADR-0027.
- **Cleanup Jobs:** Expired sessions, refresh tokens, invitations, and dead Redis worker jobs need periodic pruning tasks.

