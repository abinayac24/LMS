# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

AgnoHire LMS: a multi-tenant LMS (Organization → Workspace → Institution). Backend is FastAPI + PostgreSQL (RLS-enforced isolation) + Redis; frontend is React 19 + TypeScript + Tailwind v4 + shadcn/ui (Vite). Phases 0–2 are built: schema, DB roles and RLS, auth (tenant and platform surfaces), RBAC/ABAC, the workspace context dependency, invitations with email via a worker, rate limiting, idempotency and audit. Phase 3 (the Super Admin portal: shell, Platform Users, Roles and Permissions, Notification Management, Dashboard) is completed. Migrations `0011` and `0012` are applied. `docs/OWED_WORK.md` lists what is deliberately deferred to later phases.

Read before non-trivial work: `docs/DECISIONS.md` (ADRs, authoritative on design), `docs/CONVENTIONS.md` (API/backend/frontend rules), `docs/RUNNING.md` (setup, first Super Admin sign-in), `docs/PROJECT_KNOWLEDGE.md` (product spec), `docs/OWED_WORK.md` (deferred work). `docs/ROADMAP.md` (phase plan) and `docs/STATE.md` (current status) also exist.

## Commands

Setup: `copy .env.example .env` and replace every `CHANGE_ME` (passwords must match inside the URLs). Run from repo root unless noted.

```powershell
docker compose up -d postgres redis                          # first start creates the 4 DB roles (empty volume only; otherwise `docker compose down -v`)
docker compose --profile migrate run --rm migrate            # alembic upgrade head (as migrator); append e.g. `downgrade base`
docker compose --profile app up backend                      # API at :8000, /api/v1/docs
docker compose --profile app up -d worker                    # invitation email worker (run ONE worker); SMTP is set in the portal (Notification Management), no Mailpit
docker compose --profile bootstrap run --rm bootstrap        # first Super Admin: prints a one-time setup link (`--reissue` before it is used)
docker compose --profile test run --rm backend-test          # ruff check + ruff format --check + mypy + full pytest (needs DB and Redis)
```

Single backend test: `docker compose --profile test run --rm backend-test pytest tests/tenancy/test_workspace_access.py -k matrix` (passing a command overrides the default lint+mypy+pytest). After hand edits run `ruff format .` in the container, since the default command only checks formatting. The full suite takes about 10 minutes. Don't run two test containers at once: they share the test Redis database, and each test flushes it. Backend without Docker: venv in `backend/`, `pip install -r requirements-dev.lock` (compiled deps may be blocked by Windows Application Control; use Docker then).

Test environment: `AGNOHIRE_REQUIRE_DB_TESTS=1` turns a missing DB or Redis into a failure instead of a skip. DB tests build a throwaway database from `AGNOHIRE_TEST_ADMIN_DATABASE_URL` (superuser) and migrate it as the migrator. HTTP tests then use `tests/auth/conftest.py::api`, which runs the real app as the restricted roles, plus `AGNOHIRE_TEST_REDIS_URL` (Redis database 15, flushed per test; never database 0).

RLS coverage check (CI runs it): `python scripts/check_rls_coverage.py` in `backend/` with `AGNOHIRE_DATABASE_URL` set.

Frontend (`cd frontend`): `npm ci`, `npm run dev` (:5172, proxies `/api` to `VITE_API_PROXY_TARGET`, default :8000), `npm run lint`, `npm run format` (prettier --check), `npm run typecheck`, `npm test` (vitest; single file: `npx vitest run src/App.test.tsx`), `npm run build`.

Dependencies are pinned exactly: backend `requirements*.in` → `requirements*.lock` (via `pip freeze`); frontend exact versions in `package.json`. Don't add dependencies without justification (ADR-0014). Arq was rejected for this reason (its `redis<6` pin; ADR-0034).

## Architecture

**Layering (backend `app/`)**: thin controllers in `api/v1/` → services → SQL. There are no ORM models: migrations in `database/migrations/versions/` are hand-written SQL, and services use `text()` or SQLAlchemy Core tables. `core/` holds config (`AGNOHIRE_*` env only, no defaults for required values), the response envelope, `AppError` (with optional headers), pagination/sort/filter helpers, the request-id middleware, JSON logging, `rate_limit.py`, `idempotency.py` and the Redis clients.

**Tenant isolation is enforced in the database** (ADR-0016–0019, 0023):
- Four non-superuser, non-BYPASSRLS roles:
  - `agnohire_migrator` owns objects (DDL).
  - `agnohire_app` handles tenant requests (RLS, no DELETE).
  - `agnohire_platform` is metadata only. It cannot tell who is calling. From 0011 it can also read and revoke platform sessions, on listed columns only (never `ip_address` or `amr`; ADR-0036).
  - `agnohire_auth` handles login, refresh and invitation accept. Each of its policies is bound to one transaction-local `app.auth_*` key (`database/auth.py::auth_session`).

  The superuser (`agnohire_lms`) is for bootstrap, test setup and seeding only.
- `tenant_session(TenantContext(...))` sets transaction-local `app.organization_id` / `app.workspace_id` / `app.user_id` via `set_config(..., true)`, never session-level `SET`. A missing context returns zero rows (fail closed).
- Every table needs ENABLE + FORCE RLS and a policy, unless exempt in `scripts/check_rls_coverage.py`. Follow the new-tenant-table checklist in `docs/CONVENTIONS.md`. Add new tables to `tests/db/helpers.py::RLS_TABLES` and the isolation matrix.
- Seeding in a migration runs as the migrator, which FORCE RLS also binds and which has no policies. Switch every table the seed reads or writes to `NO FORCE` for that transaction and force it again before commit, as `0009` and `0011` do (forgetting `roles` made 0011 find zero rows).
- System roles (`roles.is_system`) are immutable for every runtime role: triggers raise unless `current_user` is the migrator or a superuser (ADR-0037). Custom platform roles are visible to the app role only to a user who holds an assignment of them, so tenants never see one.

**Request trust chain** (never trust a client-supplied id):
1. `auth/principal.py`: validates the JWT (audience `tenant` or `platform`) AND re-reads the session row on every request, so revocation is immediate. Tokens carry no workspace.
2. Tenant routes `/api/v1/workspaces/{workspace_id}/...` depend on `WorkspaceAccessDep` (`tenancy/dependencies.py`). It is the only code allowed to build a workspace-bearing `TenantContext`, which it does by proving the caller's own ACTIVE workspace membership and an ACTIVE workspace and organization. Every refusal is one `403 WORKSPACE_ACCESS_DENIED`, and every outcome runs the same SQL statements. Routes open sessions with `access.session()`.
3. Permissions: `authorization/dependencies.py::require_permission("res.verb")` (tenant) or `require_platform_permission(...)` (platform), plus `authorize(access, code, resource)` for record-level checks. These run on the pure `authorization/policy.py::evaluate`, with grants loaded live per request (`grants.py`). Unknown conditions deny. Never branch on role names.
4. Platform routes `/api/v1/platform/...` sit behind `PlatformActor` (an active platform role, re-checked per request). A test fails if a platform route doesn't.

**Architecture pin tests** fail the build when a trust boundary widens, so update them deliberately with a reason:
- Modules allowed to call `platform_session(`: `tests/test_invitation_tokens.py`.
- Modules allowed to write context settings: `tests/test_context_setters.py`.
- Modules that build a workspace context: `tests/tenancy/test_pins.py`.
- No seeded role names in `app/`: `tests/test_no_role_names.py`.
- Workspace policies always use workspace context: `tests/db/test_policy_allowlist.py`.
- Every platform route requires a permission (outside reviewed list): `tests/platform_admin/test_permission_pin.py`.
- Exact permission sets of the seeded platform roles: `tests/auth/test_authorization.py::EXPECTED_ROLE_PERMISSIONS` and `tests/db/test_rbac_tables.py`. When a migration adds a permission to them, update both and keep the comparisons exact. `tests/db/helpers.py::load_migration` reads a migration's seed lists and fails loudly if the file or list is missing.

**Cross-cutting behaviour**:
- **Rate limits** (Redis, fixed window): auth and invitation endpoints fail CLOSED (503) when Redis is down, and the limit is applied before any password hashing. Tenant routes fail OPEN.
- **Idempotency**: create and resend require an `Idempotency-Key`, scoped by tenant and actor. Only identifiers are stored.
- **Audit**: `audit/writer.py` allow-lists value keys and rejects anything email-like. Denied access is recorded via `audit/denied.py` (flood-guarded; never fails the request).
- **Invitation tokens** are HMAC-derived from id and version and never stored or returned (ADR-0026). They are only emailed by the worker (`workers/`: Redis list queue, `@tenant_job` context validation, enqueue only after commit).
- **Mail settings** (ADR-0041): the worker resolves the SMTP settings per job in `mail/config.py`: the row saved from the portal (Notification Management, `email_settings`, platform role only) wins, `AGNOHIRE_SMTP_*` is the fallback. The password is Fernet-encrypted (`core/secret_box.py`, key `AGNOHIRE_SETTINGS_ENCRYPTION_KEY`) and write-only: never put it in a response, log or audit event. Hosts an admin types go through `mail/targets.py` (fixed ports, no loopback or link-local outside local/test). The tests set a throwaway key in `tests/conftest.py`.
- **Accounts**: TENANT and PLATFORM accounts never share an email (ADR-0024).

**API**: everything is under `/api/v1/` and uses the `{success, message, data, meta{request_id}}` / `{success:false, error{code,details}}` envelope from `core/responses.py`. Raise `AppError` for expected errors and never leak exception text. Sorting and filtering use allow-lists (`resolve_sort` / `validate_filters`); pagination uses `PageDep`.

**Test gotchas**:
- `audit_events` is append-only and shared across tests. Scope assertions by `request_id` or by a start timestamp.
- Use fresh emails per test, since invitations and accounts are never deleted.
- Inbound `X-Request-ID` must be 8–64 characters of `[A-Za-z0-9-]` (no underscores), or the server replaces it.
- Test-only routes are mounted on the test app (`cast(FastAPI, api.app).include_router(...)`), never in the product.

**Frontend (`frontend/src`)**:
- Routing is fully implemented via `react-router` 7 data router (`app/router.tsx`, `App.tsx`, `routes/guards.tsx`, `layouts/AppShell.tsx`, `components/layout/`).
- The access token lives in module memory only (`auth/session.ts`, single-flight refresh), and the refresh token is an httpOnly cookie. `withAccessToken()` runs an authenticated call with refresh-and-retry, and `api/platform.ts` wraps it for `/api/v1/platform/...`.
- API calls live in `api/` and send `X-Requested-With: agnohire` on cookie endpoints.
- The UI reads permission codes from `/platform/auth/me` (`auth/permissions.ts`, `modules/registry.ts` lists the 18 modules). It never branches on role names, and hiding things is cosmetic: the server enforces.
- shadcn components are hand-copied (no CLI) into `components/ui/` and import from the unified `radix-ui` package. Shared building blocks (DataTable, ConfirmDialog, States, KpiCard, StatusBadge, Field, FormSection, Notifications) are in `components/shared/`. Server state uses TanStack Query.
- Use the Arctic design tokens in `styles/globals.css` through semantic classes, never raw hex.
- Only the Super Admin pages exist. Tenant sign-in and accept pages are owed.

**CI** (`.github/workflows/ci.yml`): Postgres and Redis service containers. The backend job runs ruff, mypy `app scripts tests`, role bootstrap, alembic upgrade, pytest and the RLS check. The frontend job runs lint, format, typecheck, test and build.
