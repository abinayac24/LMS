# Decisions Log (ADR-style)

Each entry: **Status** (Accepted / Superseded), the decision, and why. New decisions are appended;
changing one means adding a new ADR that supersedes it. Spec reference: `PROJECT_KNOWLEDGE.md`.

## ADR-0001: Locked technology stack
**Status:** Accepted (original decision)

React.js, shadcn/ui, Python, PostgreSQL with Row-Level Security, Redis, REST under `/api/v1/`,
OpenAPI/Swagger, RBAC + ABAC + resource-level checks, a background-worker architecture, and
tenant-aware object storage. Nothing may be added, swapped or replaced without explicit approval.
Modular monolith; no microservices.

## ADR-0002: Tenant hierarchy and isolation boundary
**Status:** Accepted (original decision)

Organization -> Workspace -> Institution. The workspace is the primary security and data-isolation
boundary. Organization membership grants no workspace data access; a workspace admin must be
assigned explicitly. The schema allows several institutions per workspace; the application enforces
one primary institution per workspace at launch. Configuration inherits Platform -> Organization ->
Workspace, access never does. The Super Admin portal has 18 modules (spec 6.1).

## ADR-0003: Python web framework is FastAPI
**Status:** Accepted (Phase 0)

FastAPI with Pydantic and Uvicorn. Why: built-in OpenAPI generation and request validation, and a
dependency-injection model that suits trusted tenant-context resolution. Alternative (custom):
hand-build routing, validation and OpenAPI. Django REST Framework was rejected because its ORM and
migrations would conflict with SQLAlchemy/Alembic and fine-grained RLS control.

## ADR-0004: Database access and migrations
**Status:** Accepted (Phase 0)

SQLAlchemy 2.x with psycopg 3 (sync driver) and Alembic. RLS policies are versioned as SQL inside
Alembic migrations, so schema and policies change together. A CI check
(`backend/scripts/check_rls_coverage.py`) fails when any table with a `workspace_id` column lacks
enabled + forced RLS or a policy. The async driver was not chosen (simpler per-request
`SET LOCAL` tenant context, fewer wheel risks).

## ADR-0005: Background worker library is Arq (install deferred)
**Status:** Accepted (Phase 0)

Arq (Redis-native, async, lightweight, fits FastAPI). Not installed in Phase 0 because no job
exists yet; it is added together with the first real job. Every tenant job must carry and validate
organization_id, workspace_id, initiating identity and operation scope.
**Superseded in Phase 2 by ADR-0034** (Arq's `redis<6` pin conflicts with redis 8.x).

## ADR-0006: Styling layer is Tailwind CSS v4
**Status:** Accepted (Phase 0)

shadcn/ui components are Tailwind-based. The Arctic palette lives as CSS variables in
`frontend/src/styles/globals.css` and is guarded by a test.

## ADR-0007: Active workspace is identified by URL path (differs from spec examples)
**Status:** Accepted (Phase 0)

Tenant routes are `/api/v1/workspaces/{workspace_id}/...`. Platform routes are
`/api/v1/platform/...`. **This differs from the spec examples**, which show `/api/v1/workspace/...`
(singular, no id). The path id is never trusted: it is validated against the caller's membership
and permissions on every request. The access token carries identity only, never the active
workspace. A header and a token claim were rejected (invisible in logs and links, stale claims
after membership changes).

## ADR-0008: Authentication strategy
**Status:** Accepted (Phase 0); implementation is Phase 1

Short-lived access JWT (about 15 minutes) plus a rotating refresh token stored hashed server-side,
revocable, delivered in an httpOnly cookie. Supports session management and revocation.

## ADR-0009: Workspace creation
**Status:** Accepted (original decision)

Super Admin and Organization Admin can both create workspaces. Org-admin creation ships behind a
feature flag until licensing and quota checks exist. The workspace and its institution are created
together in one transaction.

## ADR-0010: Admin invitations
**Status:** Accepted

Invited by email: single-use hashed token, expiry **72 hours** (configurable), no password in the
email, email locked on the accept page.

## ADR-0011: Super Admin access limits and "Myself" as workspace admin
**Status:** Accepted (Phase 0)

Super Admin sees workspace metadata only; tenant data requires approved, scoped, time-limited,
audited support access. **Super Admin cannot self-assign into a tenant.** "Myself" as workspace
admin is allowed for **Organization Admins only**, as an explicit, audited choice.

## ADR-0012: Subdomains are optional
**Status:** Accepted (Phase 0)

Path-based workspace routing works everywhere. Custom domains arrive later under Tenant
Configuration (priority P4).

## ADR-0013: Academic structure is owned by workspace admins
**Status:** Accepted (Phase 0)

Campuses, departments, programs, academic years, semesters, batches and sections are managed by
workspace admins. Resolves the conflict with Super Admin module 4: Super Admin Institution
Management is limited to institution profile/metadata and consistent with "metadata only".

## ADR-0014: Phase 0 tooling and dependencies
**Status:** Accepted (Phase 0)

- Python **3.13** pinned (`backend/.python-version`).
- Vite is the frontend build tool (approved explicitly).
- Docker Compose for PostgreSQL 17.5 and Redis 7.4.5 (pinned tags). Credentials come from `.env`.
- Object storage provider **deferred**; design stays S3-compatible with tenant-aware paths.
- Only dependencies that Phase 0 code uses are installed (so no Arq yet). Pinned versions live in
  `backend/requirements.lock`, `backend/requirements-dev.lock` and `frontend/package-lock.json`.
- CI is GitHub Actions.

| Dependency | Reason |
|---|---|
| fastapi, uvicorn | REST framework + OpenAPI; ASGI server |
| pydantic-settings | Environment-based configuration (pydantic comes with FastAPI) |
| sqlalchemy, psycopg[binary] | Database layer and PostgreSQL driver (health check; Phase 1 tables) |
| alembic | Migration environment (no migrations yet) |
| redis | Redis client (readiness check) |
| pytest, httpx, ruff, mypy | Tests, API test client, lint/format, type checking |
| react, react-dom, vite, @vitejs/plugin-react, typescript | Frontend shell and build |
| tailwindcss, @tailwindcss/vite | Styling (ADR-0006) |
| class-variance-authority, clsx, tailwind-merge | shadcn/ui component conventions |
| argon2-cffi | Argon2id password hashing (ADR-0025). **Compiled** (cffi extension; binary wheels exist for Linux/Windows/macOS; runs in the Docker image). Brings `argon2-cffi-bindings` (compiled) and `cffi` (compiled), `pycparser` (pure). Phase 2 |
| PyJWT | Access-token signing/verification, HS256 (ADR-0025). Pure Python (HMAC needs no `cryptography`). Phase 2 |
| lucide-react | Icons (shadcn default icon library) |
| vitest, jsdom, @testing-library/react | Frontend tests |
| eslint, @eslint/js, typescript-eslint, eslint-plugin-react-hooks, prettier | Frontend lint/format |
| @types/react, @types/react-dom, @types/node | TypeScript types |

## ADR-0015: Admin Email is required on Create Organization
**Status:** Accepted (Phase 0)

Every organization is created with a first admin invited by email, so no organization exists
without an admin.

## ADR-0016: Database roles and who may do what
**Status:** Accepted (Phase 1)

Three LOGIN roles, none superuser, none BYPASSRLS, created by the idempotent script
`infra/db/bootstrap_roles.sh` (run by the superuser: compose first start, CI step). Migrations only
GRANT to them and fail loudly if they are missing.

| Role | Purpose | Reach |
|---|---|---|
| `agnohire_migrator` | Owns every object; runs Alembic (DDL) | Never used by the running app |
| `agnohire_app` | All tenant requests | DML only, subject to RLS; no DELETE except `role_permissions` |
| `agnohire_platform` | Provisioning / platform metadata services | See ADR-0018 |

The compose superuser exists for bootstrap, tests and seeding only. Superusers and BYPASSRLS roles
ignore every policy, which is why the app and platform roles are checked for both attributes in CI
(`scripts/check_rls_coverage.py`). `FORCE ROW LEVEL SECURITY` also binds the table owner, so the
migrator cannot read tenant rows either; seeding uses a superuser connection (test/local only).
The local Postgres volume must be recreated once for the init script to run.

## ADR-0017: Tenant context and fail-closed RLS
**Status:** Accepted (Phase 1)

The context is three transaction-local settings, applied with `set_config(..., true)` (the function
form of `SET LOCAL`) on the same connection and transaction the caller then uses:
`app.organization_id`, `app.workspace_id`, `app.user_id`. `tenant_session(TenantContext)` is the only
supported way to get a tenant session. Policies read them through `app_organization_id()`,
`app_workspace_id()` and `app_user_id()`, which return NULL for unset/empty values, so every
comparison is false and **no rows are returned** (missing context never means "no filter"). A
malformed value raises. Never session-level `SET`: it would leak across pooled connections (a test
proves reuse of a pooled connection sees nothing). Org-only context never opens workspace tables.
A user-only context lets a caller read their own membership rows, so Phase 2 can resolve
memberships before choosing a workspace. The HTTP middleware that derives the workspace from
`/api/v1/workspaces/{workspace_id}/...` and validates membership is Phase 2; the database trusts the
context it is given.

## ADR-0018: Platform role is metadata-only, not a bypass
**Status:** Accepted (Phase 1). **Amended by ADR-0036** (Phase 3: reads and revokes
platform-audience sessions, listed columns only).

`agnohire_platform` has explicit policies and grants on metadata tables only (organizations,
workspaces, institution profiles, memberships, roles, permissions, audit append, users). Future
tenant-data tables (academic structure, LMS content) are never granted to it; a test with a probe
table proves it is stopped by RLS even when it holds SELECT. Support access to tenant data later goes
through time-limited, approved, audited security-definer functions (ADR-0011).

- **`users` reads are minimized:** column-level grants (SELECT on identity/audit columns only,
  INSERT/UPDATE on a short column list). New sensitive columns get no grant unless a migration adds
  one deliberately. Phase 1 `users` holds no credentials or other personal data beyond email/name.
- **Organization-admin workspace creation uses the platform role.** The platform role cannot know
  who the caller is, so application code MUST verify that the caller administers the target
  organization before opening a platform session (and must stay behind the feature flag of
  ADR-0009).
- **Org-context read branch on `institutions`:** Org Admins can read their workspaces' institution
  profiles (SELECT only). This branch must NOT be added to future academic-structure tables.
  `tests/db/test_policy_allowlist.py` fails if any other app policy on a workspace-scoped table skips
  the workspace context, so adding one is a deliberate, reviewed change.

## ADR-0019: Tenant keys, composite foreign keys and immutability
**Status:** Accepted (Phase 1)

Every workspace-scoped table carries `organization_id` and `workspace_id` with the composite foreign
key `(workspace_id, organization_id) -> workspaces(id, organization_id)`; later tables reuse the
pattern (institutions also exposes `UNIQUE (id, workspace_id, organization_id)` for children).
Triggers make `id`, `organization_id`, `workspace_id` (and `user_id`/`scope` where relevant)
immutable, and `organizations.code` / `workspaces.code` immutable after creation. `version` and
`updated_at` are maintained by a trigger, not by the client.

Deviation recorded: `role_permissions` has **no tenant columns**. It inherits its scope from its
role: its RLS policies test the role with `EXISTS` on `roles` (itself under RLS), so it cannot
point at another tenant's role and needs no nullable composite key (platform/organization roles have
no workspace). `permissions` is a global catalog and is the only RLS-exempt table besides
`alembic_version` (explicit list in `check_rls_coverage.py`).

## ADR-0020: Soft delete, uniqueness and the workspace limit
**Status:** Accepted (Phase 1)

Soft deletion (`deleted_at`) with partial unique indexes `WHERE deleted_at IS NULL`, so deleted codes
can be reused. Organization code, subdomain and user email are unique platform-wide; workspace code
is unique per organization; institution and role codes per workspace/organization/platform scope.
`organizations.max_workspaces` is enforced by a database trigger that locks the organization row
(race-free) and ignores soft-deleted workspaces. Status columns are TEXT + CHECK (not PG enums).
Only core columns exist in Phase 1; profile and billing fields arrive in later migrations.

## ADR-0021: audit_events is append-only; pseudonymization note
**Status:** Accepted (Phase 1)

No UPDATE, DELETE or TRUNCATE for any role: app/platform have no privilege, and triggers (ENABLE
ALWAYS, so they also fire under `session_replication_role = replica`) stop even the owner and
superusers. Limitation: a superuser or the table owner can still disable the triggers with DDL;
tamper evidence (hash chain or external sink) is a future improvement.

**Erasure requests (future work).** Audit rows store only `actor_user_id` (no names or emails). An
erasure request is met by pseudonymizing the `users` row, never by editing audit rows. `before_values`
and `after_values` must therefore never contain personal data, or must be redacted before writing;
that rule has to be enforced by the audit-writing code in Phase 2+. A formal retention/pseudonymization
procedure is still to be designed.

## ADR-0022: Phase 1 scope choices
**Status:** Accepted (Phase 1)

Hand-written SQL migrations, no ORM models yet (they arrive with the Phase 2 features). The
`role_assignments` table (user -> role) is deferred to Phase 2 with the RBAC engine, so memberships
carry no role. `scripts/check_rls_coverage.py` now fails closed: every table must have forced RLS and
a policy unless it is on the exempt list, and the app/platform roles must not be superuser or
BYPASSRLS. No new dependencies were added.

## ADR-0023: A fourth database role, agnohire_auth, for unauthenticated auth paths
**Status:** Accepted (Phase 2). Amends ADR-0016 (three roles become four).

Login, refresh and invitation acceptance run before any tenant context exists, so neither the app
role (needs a known user id) nor the platform role (metadata only, ADR-0018) fits. A fourth LOGIN
role, `agnohire_auth`, is created by `infra/db/bootstrap_roles.sh` (none superuser, none
BYPASSRLS; checked in CI like the others). Its design rule: **every policy is bound to exactly one
transaction-local key** (`app.auth_email`, `app.auth_user_id`, `app.auth_invitation_id`,
`app.auth_invitation_token_hash`, `app.auth_refresh_hash`), set by the auth service after it has
parsed the credential or token it was given. With no key set the role sees nothing, so a code path
that forgets one fails closed (same idea as ADR-0017). It holds no privilege on workspace data,
roles, institutions or memberships (reads), reads `users` only by email/id, and may write only
what accepting one specific live invitation entails (ADR-0026). It appends audit events from a
fixed allow-list of `auth.*`/`invitation.*` actions and cannot read audit events. `user_credentials`
and `refresh_tokens` are readable by this role alone. An existing local database needs the role
added once (see `docs/RUNNING.md`). Rejected: reusing the platform role (would widen a metadata
role into credential access) and SECURITY DEFINER functions (FORCE RLS binds the owner too).

## ADR-0024: Platform and tenant accounts are separate (second email for staff)
**Status:** Accepted (Phase 2)

`users.account_type` is `TENANT` or `PLATFORM` and is immutable. Memberships and platform role
assignments carry a constrained copy as a composite foreign key `(user_id, user_account_type) ->
users(id, account_type)`, so the database itself refuses (a) a tenant membership for a platform
account and (b) a platform-scope role for a tenant account. The platform role cannot choose the
type (no INSERT/UPDATE grant on the column); a platform account is created only by accepting a
platform invitation. This is stronger than the spec's "unless a membership exists" and implements
ADR-0011 (Super Admin cannot self-assign into a tenant).

**Consequence: email is unique platform-wide (ADR-0020), so a person who needs both a Super Admin
account and a tenant account must use two different email addresses.** There is no way to link or
merge the two accounts; a staff member who also administers a customer workspace is invited to
that workspace under a second email. This is intentional and must be explained in onboarding
material and in the platform-user invitation UI.

## ADR-0025: Credentials, sessions and refresh tokens
**Status:** Accepted (Phase 2); implemented in Phase 2 Step 2 (see "Behaviour" below)

Tables `user_credentials` (hash, failure counters, lock time), `auth_sessions` (one row per login
family: audience `tenant`|`platform`, `amr` method list so MFA can be added without a schema
change, expiry, revocation with reason) and `refresh_tokens` (SHA-256 hash only, `used_at`,
`replaced_by`). Rotation marks the presented token used and issues a replacement; presenting a
USED token is reuse and revokes the whole session. Nothing can DELETE sessions or tokens (kept so
reuse stays detectable) and a revoked session can never be revived (trigger, applies to
superusers too). The app role may only list and revoke the caller's own sessions (user-only tenant
context); everything else goes through the auth role. The access JWT carries identity only, never
the active workspace (ADR-0007). Cleanup of expired rows is a later job.

**Behaviour (Step 2).**
- *Passwords:* Argon2id with the library's RFC 9106 low-memory defaults; a stored hash with weaker
  parameters is upgraded at the next successful login. Policy (length from settings, no common or
  personal passwords, no composition rules) applies where a password is SET, never at login.
- *Access token:* HS256 JWT, 15 minutes, `iss`/`aud`/`sub`/`sid`/`jti`/`amr`/`iat`/`exp`; `aud` is
  `tenant` or `platform`; a `kid` header names the key. Every request ALSO checks that the session
  is live and the account active, so logout and revocation apply immediately. Rotating
  `AGNOHIRE_JWT_SIGNING_KEY` (and `AGNOHIRE_JWT_KEY_ID`) signs everyone out; the API refuses to
  boot without a key of at least 32 characters.
- *Refresh token:* 256-bit random, stored as SHA-256, delivered only in an httpOnly, Secure,
  SameSite=Strict cookie whose Path is `/api/v1/auth` (tenant) or `/api/v1/platform/auth`
  (platform); single use; the session also has an absolute lifetime (30 days by default).
  Concurrent refreshes with one token count as reuse (no grace window): clients must serialize
  refresh calls.
- *CSRF:* API routes take the access token from the Authorization header, which a cross-site
  request cannot add. The three cookie endpoints (login, refresh, logout) require an allow-listed
  `Origin` AND `X-Requested-With: agnohire`; a cross-site page cannot send that header without a
  CORS preflight, which the API never approves.
- *Failures and enumeration:* every login failure (unknown email, wrong password, locked,
  suspended, wrong surface) returns the same 401; a dummy Argon2 verification equalizes timing.
  Five consecutive failures lock the account for 15 minutes (settings); a locked account also
  returns the generic 401. Redis-based per-IP/per-email throttling arrives in Step 6.
- *Audit:* login success/failure, lockout, refresh reuse, logout and session revocation are
  written with the actor's user id and non-personal reason codes only (allow-listed keys, emails
  rejected by the writer).
- *Not yet:* the per-IP rate limits, invitation acceptance (sets passwords), and the permission
  engine; `/auth/me` returns identity and membership ids only.

## ADR-0026: Invitation tokens and acceptance
**Status:** Accepted (Phase 2). Implemented so far for PLATFORM-scope, new-account invitations
only (slice A); the remaining scopes, resend/revoke and email are tracked in `docs/OWED_WORK.md`.
Issuing runs on the platform role behind an explicit `InvitationIssuer` capability that only
trusted code builds (a test pins that app code never constructs one); preview/accept run on the
auth role; every bad token gives one uniform 400.

The token is `<invitation_id>.<HMAC(AGNOHIRE_INVITATION_TOKEN_KEY, id:token_version)>`; the
database stores only `sha256(token)`, so no plaintext token sits in the database or in a Redis
job payload (the email job recomputes it). Resend bumps `token_version` and expiry, which kills the
old token; accepted and revoked invitations are frozen by a trigger (a used token can never be
revived). One pending invitation per scope, target and email. The app and platform roles can write
`token_hash` but never read it back (column privileges). Acceptance runs on the auth role in one
transaction; its INSERT policies on users, credentials, memberships and role assignments require a
PENDING, unexpired invitation named by the transaction key and rows that match it exactly (scope,
organization, workspace, role, and the invitation's email, which is therefore locked at the
database level). An invitation to a suspended workspace or organization cannot be accepted. Email
is sent by a background job after commit (no transactional outbox yet; resend is the recovery).

## ADR-0027: Organization-level invitation and assignment routes are deferred to Phase 5
**Status:** Accepted (Phase 2). Records work Phase 5 must do.

ADR-0007 defines no organization-level tenant route, so in Phase 2 organization-admin invitations
are issued only through platform routes. When Phase 5 adds organization routes (for example
`/api/v1/organizations/{organization_id}/...`) it must: add an organization-context app policy on
`invitations` (create/renew/revoke for `scope = 'organization'`, mirroring `inv_app_workspace`),
add an organization-context policy on `role_assignments` for organization-scope rows, add both to
`tests/db/test_policy_allowlist.py` as reviewed approvals, extend the isolation matrix, and verify
an organization-only context still reads no workspace data (ADR-0018). Until then an
organization-only context sees no invitations and no role assignments (tests pin this).

## ADR-0028: RBAC data model
**Status:** Accepted (Phase 2); engine lands in Phase 2 Step 3

Permissions are rows `<resource>.<verb>` seeded by migration (verbs from spec 4.1 per resource,
curated list, not a cartesian product). `role_assignments` binds a user to a role at scope
platform, organization or workspace, with `resource_ids` (ABAC allow-list per resource type, so a
permission can apply to chosen resources only) and optional `expires_at`; `role_permissions` and
template rows carry `conditions` (ABAC, format fixed by the Step 3 engine; seeded as `{}`).
Composite foreign keys make the database refuse a role from another scope, organization or
workspace, and an app-role write requires the assignee to be an ACTIVE member of the workspace.
Platform system roles are real rows; organization and workspace roles are created from
`role_templates` (global catalog, readable only with some real context, writable by no runtime
role). Everything is data: no authorization decision references a role name. Seeding runs as the
migrator, so the two forced-RLS tables that receive rows (`roles`, `role_permissions`) are
switched to NO FORCE and back inside the migration transaction. `ra_app_self_select` is an
approved user-self read branch (assignment metadata, not tenant data).

## ADR-0029: Seeded platform roles are readable in any tenant context
**Status:** Accepted (Phase 2). Records an existing Phase 1 policy now that rows exist.
**Amended by ADR-0037** (Phase 3: only SYSTEM platform roles are readable by tenants; custom
platform roles are hidden; system roles are immutable in the database).

`roles_app_select` (migration 0005) lets the app role read platform-scope roles whenever ANY real
context is set (organization, workspace or user; with none, nothing is visible). Migration 0009 now
seeds three platform system roles (`platform_owner`, `platform_security_admin`, `platform_auditor`)
so every tenant context, including a user-only one, can read those three role rows and their
permission links. Why this is accepted: they are global role DEFINITIONS (a code, a name, a list of
permission codes), not tenant data and not assignments; the request pipeline must be able to
resolve a platform user's permissions from a user-only context before any tenant exists
(ADR-0017); and who HOLDS a platform role is protected separately (`role_assignments` is visible
only to its holder, ADR-0028). Consequences: a tenant user can learn that these role names exist and
what they permit; do not put anything sensitive in a platform role's name or description. Platform
roles are never visible as assignments, and the app role cannot create or edit them (`is_system`
rows are outside the writable-role predicate). `test_user_only_context_sees_only_own_memberships`
pins it: all platform roles (counted from the database as superuser) and no organization or
workspace role.

## ADR-0030: First Super Admin bootstrap by one-time setup link
**Status:** Accepted (Phase 2)

`python -m scripts.bootstrap_super_admin` (Docker: `docker compose --profile bootstrap run --rm
bootstrap`) reads `AGNOHIRE_BOOTSTRAP_ADMIN_EMAIL` and `_NAME` from the environment, issues a
PLATFORM invitation for the top platform role (`platform_owner`) through the same service the
accept endpoint uses, and prints the setup link once. The link is
`<AGNOHIRE_APP_BASE_URL>/accept-invitation#token=<token>&name=<name>`; the token sits in the URL
fragment, which browsers never send to servers, so it stays out of access logs and Referer headers.
The admin chooses their own password on that page, so **no password exists anywhere**: there is no
password setting that is used, and a password found in the environment makes the command refuse.
It refuses placeholder or missing values, staging/production without `--confirm-production` (and
in production a non-https link base), a missing or short invitation key, a platform account that
already exists, and a pending invitation for the email, unless `--reissue` (which revokes the
pending one first). An email that already has an account is always refused until the
existing-account flow exists (docs/OWED_WORK.md). The command never uses logging; issuing and
revoking are audited without personal data (actor NULL: an operator, not a user).

## ADR-0031: The authorization engine (Phase 2, Step 3)
`authorization/policy.py` is a pure function: a request is allowed only if one grant passes every
rule, otherwise denied. Rules: the grant code is the action or its `_all` form (`x.update_all`
satisfies `x.update`; `manage` implies nothing); the action's resource type must equal the
resource's type; scope matching (platform everywhere, organization by organization id, workspace by
both ids; a resource that states no organization or workspace never matches a tenant grant);
`resource_ids` allow-lists ("this subject, not all"; a collection or create cannot be proven in a
list, so it is denied); own-records ownership for the plain verbs view/update/delete when the record
has an owner; per-permission conditions (`status_in`, `owner_only`), where any unknown key or
malformed value DENIES, so a typo can never widen access. Malformed stored `resource_ids` become an
empty list for the same reason.

Grants are loaded on every request (no cache) from active, unexpired, undeleted assignments with
undeleted roles, evaluated against the database clock, so revocation, suspension, expiry, deletion
and permission changes apply on the next request with the same token. A denial is one uniform 403
`PERMISSION_DENIED` that never names the permission. Resource ids and organization/workspace ids
used in a decision come from a record the server loaded, never from the request.

Platform assignment changes (`authorization/assignments.py`) require an authorized `PlatformActor`,
refuse changing your OWN assignment (nobody locks themselves out or promotes themselves), keep a
revoked assignment revoked, and audit each change without personal data. That module is the second
reviewed user of the platform database session. Denied-access audit events wait for Step 6
(flooding protection); the tenant gate waits for the tenant context (Step 4).

## ADR-0032: The workspace context dependency (Phase 2, Step 4)
`get_workspace_access` (`tenancy/dependencies.py`) is the only place a request becomes a
workspace-bearing `TenantContext` (a test pins this). The path workspace id is a claim, proven in two
read-only steps: (1) the caller's OWN `workspace_memberships` row for it must be ACTIVE and not
deleted, read in a user-only context, and the organization id is taken from that row, never from
the client; (2) in the full context that row justifies, the workspace and its organization must both
be ACTIVE and not deleted. Only a workspace membership opens a workspace: an organization
membership never does, and workspace access does not require an organization membership (no schema
link exists between them). `provisioning_status` is not checked yet (a Phase 3 workflow).

Every refusal (not a member, nonexistent workspace, invited/suspended/removed/deleted membership,
suspended/inactive/deleted workspace or organization) is the same `403 WORKSPACE_ACCESS_DENIED`, even
for real members of a suspended tenant, so the response never reveals which tenants exist or why.
Every outcome also runs the same statements in the same order (a miss still runs the state query,
in a context where RLS returns nothing); a test pins the statement sequence. Wall-clock timing is not
asserted and is not a guarantee. A malformed id is FastAPI's 422, which reveals nothing.

`require_permission(code)` and `authorize(access, code, resource)` build the policy decision on the
verified context and the grants loaded live (ADR-0031). The route-level resource is built from the
verified organization/workspace; record-level resources must come from a record the server loaded.
`GET /workspaces/{id}/access` returns the caller's permissions in that workspace. Denied-access audit
events remain Step 6.

## ADR-0033: Rate limiting, idempotency and denied-access audit (Phase 2, Step 6)
Redis fixed-window limits, one atomic Lua call each (`core/rate_limit.py`). Unauthenticated
endpoints are limited BEFORE any password hashing: login per client IP and per account (a hash of
the normalized email, charged whether or not the account exists, so the limiter reveals nothing
about accounts); refresh and logout per IP, separately; invitation preview and accept per IP,
separately. Tenant routes: per organization + workspace + user (`rl:org:{o}:workspace:{w}:user:{u}:api`),
charged only after the workspace is proven, so refused probes spend nobody's budget. Failure mode is
chosen per call site: the auth and invitation endpoints FAIL CLOSED (503) when Redis is down, because
they are the brute-force surface; tenant routes FAIL OPEN (logged), so a Redis outage does not take
the product down. A limited response is `429 RATE_LIMITED` with `Retry-After`. The client IP is still
the direct peer address (no X-Forwarded-For until the deployment architecture names a trusted proxy).

Idempotency (`core/idempotency.py`): `Idempotency-Key` (8-128 chars) scoped by organization +
workspace + actor (or platform + actor), fingerprinted by request content. Same key and request
replays the stored result; same key with a different request is 422; same key while the first is
running is 409; a failed operation releases the key. Only identifiers are stored, never secrets
(invitation tokens are derived from the invitation id, so a replay recomputes them). It fails closed.
The database unique indexes stay the last line of defence.

Denied-access audit (`audit/denied.py`): `auth.access_denied` (workspace, permission, platform) and
`invitation.accept_failed`, written through the auth role whose allow-list already named them (no
migration). The audit row records the real reason even though the client always sees one uniform
message. The path workspace id is stored only as a claim (`resource_id`), with no organization or
workspace column, because those columns are for verified ids; verified-context denials do fill them.
Flooding protection: at most one event per (kind, caller, reason, target) per window (default 60 s),
via Redis `SET NX EX`. If Redis is down the event is written anyway, and any audit error is logged
and swallowed so a 403 is never turned into a 500. Writing the event adds work on the refusal path
only; the statement-sequence test pins the application database's work, and timing is still not a
guarantee (ADR-0032).

## ADR-0034: An in-house Redis job queue and worker instead of Arq (Phase 2, Step 5)
The latest Arq (0.28.0) requires `redis[hiredis]<6`; the project pins redis 8.1.0, and hiredis is a
compiled extension. Adopting Arq would have downgraded redis across the codebase and added compiled
code, for one job type. Decision (the user's): build a small queue on the existing redis client, with
no new dependency. `app/workers/queue.py`: ready list (RPUSH), reliable fetch (BLMOVE into a
processing list, so a crashed worker loses nothing and `recover()` re-queues on start), a delayed
sorted set for retries, and a capped dead list. Delivery is at-least-once; run ONE worker instance
until a lease scheme exists. Payloads hold identifiers only (never an address, token or link); dead
entries keep the job name, attempt and a short reason code.

`@tenant_job` (`workers/jobs.py`) is the ADR-0005 rule made executable: the payload must have exactly
the expected shape, its scope must match which ids are present, the organization must exist and be
ACTIVE, and the workspace must belong to THAT organization and be ACTIVE; otherwise the job is
rejected (never retried, never run). The worker has no request to take a context from, so these
checks and the invitation read use the platform database role (metadata only, ADR-0018); that makes
`workers/jobs.py` and `workers/email_jobs.py` reviewed platform-session users (pinned by a test).

Mail: `MailSender` interface, stdlib `smtplib` `SmtpSender` (Mailpit locally on port 1025, web inbox
on 8025, loopback only). Errors carry only the exception type; bodies and links are never logged.
Retry: `email_retry_seconds` between attempts, `email_max_attempts` then the dead list; unconfigured
mail retries rather than dropping. Invitation email is enqueued AFTER the commit (post-commit
enqueue, not a transactional outbox): a crash or queue outage in between leaves a valid invitation
with `email_queued: false`, and "resend" is the recovery. The outbox stays a recorded improvement.

## ADR-0035: Invitation management, all-scope accept, existing accounts (Phase 2, Step 5)
Management: `/api/v1/platform/invitations` (create, list, get, resend, revoke; platform, organization
and workspace scopes; permissions `invitation.create|view_all|update|delete`) and
`/api/v1/workspaces/{id}/invitations` (workspace scope only). Organization-scope invitations are
issued by Super Admins until the organization routes exist (ADR-0027, Phase 5). Create and resend
require `Idempotency-Key` (ADR-0033); lists use the pagination envelope with allow-listed sort and
filters. The request body names only email and role (and, for platform routes, the target): unknown
fields are refused, the workspace comes from the proven context, and the database's composite keys
reject a role or target that does not match. The invitation token is NEVER returned by any
endpoint: it is derived from id and version (ADR-0026) and only emailed. Resend bumps
`token_version` and the expiry, so the old link dies; accepted and revoked invitations stay frozen.
Every action is audited (`invitation.created|resent|revoked|accepted`) without personal data.

Accepting works for every scope. A NEW account is created with a chosen password
(`POST /invitations/accept`): tenant scopes create a TENANT account plus an organization or workspace
membership and a role assignment, all through the auth role's narrow policies. An EXISTING tenant
account signs in and calls `POST /invitations/accept-existing` with only the token: the invitation's
email must be the signed-in account's own, and no password is handled and no second account exists.
Already being a member is refused with the same uniform 400. A platform email invited to a tenant
scope (or the reverse) can never accept (ADR-0024): issuing refuses it on the platform surface with
one generic 409; the workspace surface cannot see other accounts, so such an invitation is accepted
into the database but is uniformly invalid at accept time (recorded gap). `preview` now also reports
`account_exists`, only to the holder of a valid token, so the page can choose between the two flows.

## ADR-0036: The platform role reads and revokes platform sessions (amends ADR-0018)
**Status:** Accepted (Phase 3, migration 0011).

Platform administrators must see and end another platform user's sessions, and the Dashboard
counts active platform sessions. Before 0011 `agnohire_platform` had no privilege on
`auth_sessions` at all. Migration 0011 grants it the minimum:
- **SELECT on listed columns only:** `id, user_id, audience, created_at, last_used_at, expires_at,
  revoked_at, revoked_reason, user_agent`. **Not** `ip_address` and **not** `amr`. No privilege on
  `refresh_tokens` or `user_credentials`.
- **UPDATE on `revoked_at, revoked_reason` only**, with `WITH CHECK revoked_reason =
  'admin_revoked'`. A revoked row is outside the policy, and the existing trigger already forbids
  reviving one. No INSERT, no DELETE.
- **Rows:** `audience = 'platform'` AND the owner is a PLATFORM account (`users.account_type`).
  Tenant sessions stay invisible: a tenant session id matches nothing, it is not merely refused.
- Revoking the session row is sufficient: refresh refuses a revoked session (`auth/service.py`), and
  the per-request principal check rejects it on the next request.

**User agent (decision, option c):** the raw `User-Agent` stays in the database. The platform role
can read it only so the server can reduce it to "browser on operating system"
(`app/auth/user_agent.py`, built only from a fixed vocabulary, so no version, device model or build
id survives). The raw string and the IP address are never returned by a platform administration
endpoint. The IP is excluded at the grant, so not even a bug in a platform route can leak it.
Pinned by `tests/db/test_platform_admin_rls.py` (the exact column sets, tenant invisibility, reason
check, no revive) and `tests/test_user_agent.py`. The API-level test arrives with the sessions
endpoint (Phase 3, slice 2).

## ADR-0037: Custom platform roles are hidden from tenants; system roles are immutable (amends ADR-0029)
**Status:** Accepted (Phase 3, migration 0011).

Phase 3 lets Super Admins create custom platform-scope roles. ADR-0029 let every tenant context read
EVERY platform role, which was harmless with only seeded definitions but would show tenants a name a
Super Admin typed. In `roles_app_select` a platform role is now visible only if it is a SYSTEM
role, or if the current user (`app_user_id()`) holds an assignment of it. The organization and
workspace branches are unchanged.
- **Why the holder exception exists:** the platform actor and the platform grant loader resolve a
  Super Admin through the APP role in a user-only context (the platform role cannot know who is
  calling, ADR-0018), so a holder must see their own custom role. Without it, a custom role would
  grant nothing. The full suite caught exactly that when the first draft hid all custom roles.
- **Why tenants still never see one:** the `EXISTS` runs under `ra_app_self_select` (own rows
  only), and tenant accounts can never hold platform roles (`ck_role_assignments_account_scope`).
  Another platform account that does not hold the role cannot see it either.
- **No policy recursion:** `role_assignments` policies do not read `roles`.

`role_permissions` follows automatically, since its app policy looks through `roles`.

System roles were protected only by the app role's writable-role predicate. `agnohire_platform` has
`USING (true)` on `roles` and `role_permissions`, so a bug in a platform route could have edited a
seeded role. Triggers `trg_roles_protect_system` and `trg_role_permissions_protect_system` refuse,
for every runtime role:
- UPDATE or DELETE of an `is_system` role
- INSERT or UPDATE that sets `is_system = true`
- any INSERT, UPDATE or DELETE of a system role's permission links

They raise `restrict_violation`. **Exempt:** `agnohire_migrator`, which seeds system roles in
migrations, and superusers, decided by `may_change_system_roles()` on `current_user`. A superuser can
disable triggers anyway, and test fixtures run as one (for example the slice B soft-delete of a
platform role). Future seeding migrations keep working as long as they run as the migrator and
switch `roles` and `role_permissions` to NO FORCE for their transaction, as 0009 and 0011 do. Both
paths are pinned by tests.

Also in 0011:
- `roles.description` (optional, at most 500 characters).
- The `dashboard.view` permission, granted to the three seeded system roles.

## ADR-0038: Phase 3 frontend stack (router, Radix, server state)
**Status:** Accepted (Phase 3). Four dependencies, all approved by the user, all pure JavaScript (no
compiled code), pinned exactly and more than two weeks old when chosen (ADR-0014):
- `react-router` 7.18.5: routing, nested layouts, deep links, a 404 route and a safe return path.
- `radix-ui` 1.8.1 (the unified package): accessible Dialog, AlertDialog, DropdownMenu, Tooltip, Tabs
  and Toast (focus trap, Escape, focus return, keyboard navigation). The shadcn component source is
  copied by hand into `components/ui/` with the file tools; the shadcn CLI is not used.
- `@tanstack/react-query` 5.105.0: caching, refetching after mutations and request de-duplication.
  The data table is our own component because the server already pages, sorts and filters.
- `@testing-library/user-event` 14.6.8 (dev): realistic keyboard and pointer tests.

Decided against, for now: a chart library (the Dashboard is counts and health; there is no time series
yet, revisit with Platform Analytics), TanStack Table (all work is server-side), and policy simulation
(deferred to Phase 5: platform grants made in the UI carry no conditions or allow-lists, so a
simulator would repeat the "effective permissions" list; it earns its place with tenant roles and ABAC).

Rules the UI follows:
- **Select and Checkbox are the native controls, styled** (Radix Select/Checkbox are not used): they
  are accessible by default and behave the same in tests.
- **The UI never branches on role names.** The menu, routes and buttons read the permission codes
  from `/platform/auth/me` (`auth/permissions.ts`, `modules/registry.ts`). Hiding is cosmetic; the
  server enforces every request.
- **Unbuilt modules** (11 of the 18) have no permission codes and no backend route. Each is gated on
  `dashboard.view` (held by every seeded system role) until its phase adds real codes, and opens a
  placeholder page ("Coming in ..."), never a broken link. Organization, Workspace, Institution and
  Audit use their existing `*.view_all` codes.
- **The access token stays in module memory** (`auth/session.ts`). `withAccessToken()` refreshes
  through the single-flight refresh and retries once on a 401; `api/platform.ts` is the only caller.
  The token never enters a URL, storage or a cookie.
- **Sign-in returns to where the visitor was going** through `/login?next=<path>`, accepted only as a
  same-origin path (`lib/returnTo.ts`): `//host`, `https://...`, backslashes and control characters
  fall back to the dashboard.
- **The session is restored lazily:** only a guarded page or the sign-in page calls `start()`, so the
  public invitation page never triggers a refresh.

## ADR-0039: Platform administration: escalation rules and platform rate limits
**Status:** Accepted (Phase 3, slice 1). Implemented in `authorization/escalation.py`,
`authorization/assignments.py`, `invitations/platform_ops.py` and `core/rate_limit.py`.

**Escalation rules** (all stated by permissions, never by role names). "Hold" means an unconditional
platform grant (no conditions, no resource allow-list) through a live assignment, so a limited grant
can never be amplified into an unlimited one:
1. *Hold what you grant.* Granting a role, restoring an assignment of it, and inviting someone into a
   platform role each require the actor to hold every permission the role carries.
2. *No acting on a more powerful account.* The target's effective permissions must be within the
   actor's held ones (grant, suspend, restore, revoke). A lesser administrator cannot touch a
   stronger one.
3. *Full authority survives.* Some active platform account must always hold every MANAGEMENT
   permission (`MANAGEMENT_PERMISSIONS`: the exact `role.*`, `role_assignment.*`, `user.view_all` /
   `user.update`, `session.view_all` / `session.delete_all` and `invitation.*` codes the portal
   needs), unconditionally. The check runs inside the changing transaction, serialised by an
   advisory lock; a change that takes the count from at least one to zero is refused with 409
   `LAST_FULL_AUTHORITY` and rolled back. An installation that already has none is not blocked.
4. *No self-change* of assignments (existing rule, kept).
Denials are one generic 403 `ESCALATION_DENIED` that never names a permission. Roles are granted by
`role_id`, not code.

*Deviation from the approved plan:* the plan said "holds every catalog permission". The catalog also
holds codes that no platform screen uses (and the test seed adds two more), so "every catalog code"
would make the rule vacuous or impossible. The invariant that matters is that the platform stays
ADMINISTRABLE, hence the explicit management list. It is still free of role names.
Rule 3 is reachable from role editing and deletion (Roles screens, later in Phase 3); for assignment
changes it is defence in depth (an actor who outranks a full-authority account is one themselves).

**Platform rate limits** (closes the owed "platform routes have no rate limit" item):
`require_platform_permission` spends the caller's budget after the permission check, so a refused
request costs nothing and every platform route is limited by construction. Reads and writes have
separate budgets (`rate_limit_platform_read` 600, `rate_limit_platform_write` 60 per window). Reads
fail OPEN when Redis is down; writes fail CLOSED (503), since they change platform state and already
need Redis for idempotency. An account's OWN routes (`/me`, own sessions) use `limit_account`, which
fails open in both directions so ending your own session still works during an outage.

**Pins:** `tests/platform_admin/test_permission_pin.py` (an account with an active, empty role must be
refused by every platform route outside the reviewed list) and the existing platform-actor pin.

## ADR-0040: Dashboard aggregates and service health (Module 1)
**Status:** Accepted (Phase 3, slice 4). Implemented in `api/v1/platform_dashboard.py`,
`platform_admin/dashboard.py`, `workers/runner.py`, and `frontend/src/modules/dashboard/`.

**What:** Replaces the empty landing page and placeholder with real platform counts and service
health monitoring for Super Admins on `/dashboard`:
- `GET /platform/dashboard/summary`: Aggregate counts only, read through `platform_session()` using the
  `agnohire_platform` database role. No tenant rows, customer names, or tenant-specific records are ever
  read or returned. Counts returned:
  - `organizations`: `total`, `active`, `suspended`
  - `workspaces`: `total`, `active`
  - `platform_users`: `total`, `active`, `suspended`
  - `active_platform_sessions`: counts active sessions with `audience = 'platform'` only
  - `pending_invitations`: split into `platform` and `tenant`
- `GET /platform/dashboard/health`: High-level operational status only (`ok`, `degraded`, or `down`)
  for four core services: `api`, `database`, `redis`, and `worker`, along with an ISO 8601 `checked_at`
  timestamp. To prevent infrastructure disclosure, no versions, hostnames, ports, internal error
  strings, stack traces, or latency numbers are ever exposed. Timeouts are short (reusing
  `health_check_timeout_seconds`), and one failing component check never causes the HTTP request itself
  to fail (non-blocking status inspection).
- **Worker Heartbeat:** `app/workers/runner.py::run_forever` writes the Redis key `worker:heartbeat`
  with `SET EX 30` on every pass of the loop. The dashboard health check reads this key: key present =
  `ok`, absent = `down`.
- **Permissions and Rate Limits:** Both endpoints depend on `require_platform_permission("dashboard.view")`.
  No schema migrations, new permissions, or new packages were needed (`dashboard.view` was already seeded
  in migration `0011`). Rate limiting is automatically inherited from the platform read budget via
  `require_platform_permission`.
- **Frontend Dashboard:** Built in `frontend/src/modules/dashboard/DashboardPage.tsx` using `KpiCard`
  for the 5 aggregate groups, `StatusBadge` for health badges (word + semantic tone, never color alone),
  an empty-state card when total organizations is zero, loading skeletons, error state with retry, a
  manual Refresh button, and a 30-second refetch interval for health.

**Deviations from plan:** The schema permits `degraded` in the health status enum, but the current
implementation produces only `ok` and `down` (a service is either reachable and responsive within its
timeout, or down; no partial/degraded health states are computed). All counts and health fields match
the approved Slice 4 plan.

## ADR-0041: Email delivery settings in Notification Management; the SMTP password is encrypted
**Status:** Accepted (Phase 3, before slice 4). User approval is to confirm. One new dependency:
`cryptography` 50.0.2 (Apache-2.0 or BSD-3-Clause, released 2026-09-30, a ready-made Linux wheel,
needs only `cffi`, which was already pinned). Implemented in `core/secret_box.py`, `mail/` (`sender.py`,
`config.py`, `targets.py`), `platform_admin/email_settings.py`, `api/v1/platform_notifications.py`
and migration `0012`. The page is `/notifications` (module 14).

**What.** A Super Admin sets the mail server in the portal instead of in `.env`: host, port, security
(none, STARTTLS or SSL), an optional username and password, and the sender address. It works with any
SMTP server (Gmail with an app password, Microsoft 365 where SMTP AUTH is allowed, Brevo, SES and
others). The page has presets that only fill in the usual host and port.

**Where it is stored.** One row in `email_settings` (a singleton: the key is a boolean fixed to true).
The password is encrypted with Fernet before it reaches the database and is never returned, logged or
audited: every response says only `password_set`. `AGNOHIRE_SETTINGS_ENCRYPTION_KEY` holds the key
(comma separated: the first encrypts, all decrypt, which is how a key is rotated). The key lives in the
environment, not the database, so a copy of the database alone does not reveal the password. Without a
key the page still saves settings that need no password, and says why a password cannot be saved
(409 `ENCRYPTION_NOT_CONFIGURED`). If the stored password can no longer be decrypted (the key was
lost), the worker stops that job with a safe error and retries once someone re-enters the password.
The table follows the usual rules: ENABLE and FORCE RLS, one policy, and only `agnohire_platform` holds
privileges (the app and auth roles hold none). A check constraint requires a username and a password
together or neither.

**Which settings mail uses.** Portal settings win; the `AGNOHIRE_SMTP_*` environment is the fallback,
which keeps local development on Mailpit working with nothing saved. The worker resolves the settings
for every job, so a change applies to the next email without a restart. "Use the server's settings"
deletes the row.

**Permissions.** Two new permissions, `notification.view_settings` and `notification.update_settings`,
granted to the platform owner role only. The password is a credential, so it is not handed to the other
seeded roles. Changing, resetting and the test button need `update_settings`.

**The test email** goes only to the signed-in administrator's own address (the recipient is not an input)
using the settings in use, is limited to 5 per minute per administrator (fails closed), and reports a
short reason (login refused, TLS failed, host not found, and so on), never the server's own text.

**Server-side request limits.** Saving settings and the test button make the server open a connection
to a host and port an administrator typed, which could be used to probe the internal network. Outside
local and test environments only ports 25, 465, 587 and 2525 are accepted, a login needs STARTTLS or
SSL, and a host that is or resolves to a loopback, link-local (which includes the cloud metadata
address), unspecified or multicast address is refused, both when saving and again when the worker uses
it. Private addresses stay allowed because an internal relay is normal. *Residual risk:* DNS can change
between the check and the connection (DNS rebinding), so this narrows the risk and does not remove it.
Only an administrator who already holds the owner-only permission can reach it, and every change and
test is audited.

**Audit.** `email_settings.updated` (outcome created or updated), `email_settings.reset` and
`email_settings.test_sent` (outcome sent or the failure category). Events carry no host, username,
address or password.

**Not done.** Microsoft OAuth2 (XOAUTH2) for Microsoft 365 tenants that have turned SMTP AUTH off, and
provider API sending. Both are separate work and would extend `SmtpConfig`. Templates and delivery logs
are shown on the page as "coming later".

## ADR-0042: Organization Management, CRM Customer Profiles & Audit Privacy
**Status:** Accepted (Phase 4).
**What:** Super Admin creates and manages organizations (Module 2) and Customer Management CRM views (Module 5).
Organization creation is atomic: within a single platform transaction, the organization row is inserted, its default
`customer_profiles` row is created, the `organization_admin` role is instantiated from the catalog template, and the
initial Tenant Admin invitation is created. Post-commit, the invitation email is enqueued to Redis.

**Audit Privacy:** Organization profile, billing, and tax records contain personal data (contact names, phones,
emails, billing contacts, and tax IDs). Under our security boundary, audit writers must NEVER write personal data
to `before_values` or `after_values` in `audit_events`. Audit events record only structural metadata, status codes,
and lists of modified field names.
*Free-text privacy caveat:* Suspension and reactivation reasons are capped in length (5–500 characters) and
captured in audit events. Administrators are instructed that reason fields must not contain sensitive personal data.

**Idempotency & Replay:** `POST /api/v1/platform/organizations` enforces the `Idempotency-Key` header scoped to
`idem:platform:actor:{user_id}:{key}`. Neither creation responses nor idempotency replay payloads ever expose
invitation tokens or links.

## ADR-0043: Column-Level Access Restriction on Organizations Table for Tenant Role
**Status:** Accepted (Phase 4).
**What:** The `organizations` table holds both tenant operational configuration (name, timezone,
locale, date format, branding) and sensitive commercial/contact data (billing details, tax registration,
primary and billing contacts, addresses, and commercial workspace limits `max_workspaces`).

**Security Boundary (Verified against live dev database):**
The `organizations` table contains exactly 44 columns. The tenant database role `agnohire_app` is
granted `SELECT` on exactly 16 safe operational columns:
- Granted (16): `id`, `name`, `code`, `type`, `status`, `provisioning_status`, `timezone`, `locale`,
  `created_at`, `updated_at`, `deleted_at`, `version`, `date_format`, `website`, `description`,
  `logo_reference`.

The remaining 28 columns are excluded from `agnohire_app` at the database privilege level, raising
PostgreSQL error 42501 (`insufficient_privilege`) on any attempted select:
- Excluded (28): `max_workspaces`, `created_by`, `updated_by`, `legal_name`, `registration_number`,
  `tax_id`, `registered_address_line1`, `registered_address_line2`, `registered_city`,
  `registered_state`, `registered_postal_code`, `country`, `primary_contact_name`,
  `primary_contact_designation`, `primary_contact_email`, `primary_contact_phone`,
  `primary_contact_alternate_phone`, `billing_same_as_registered`, `billing_address_line1`,
  `billing_address_line2`, `billing_city`, `billing_state`, `billing_postal_code`,
  `billing_country`, `billing_contact_name`, `billing_contact_email`, `billing_contact_phone`,
  `billing_currency`.

## ADR-0044: Dedicated Platform-Only Isolation for customer_profiles
**Status:** Accepted (Phase 4).
**What:** Module 5 Customer CRM metadata (`customer_profiles` table, storing account manager links,
lead sources, and internal notes) belongs strictly to platform operations.

**Security Boundary:**
`customer_profiles` is granted exclusively to `agnohire_platform` (`GRANT SELECT, INSERT, UPDATE`).
Zero privileges are granted to `agnohire_app` or `agnohire_auth`. Forced Row-Level Security
is enabled and enforced (`ALTER TABLE customer_profiles FORCE ROW LEVEL SECURITY`), with policy
`customer_profiles_platform_all` applying to `agnohire_platform`. Tenant roles cannot read,
insert, or modify any customer profile record under any circumstance.

## Still open
Object storage provider; code-execution infrastructure; search engine; WebSocket/real-time
architecture; payment gateway; AI provider and metering; deployment architecture; billing model;
final institution-to-workspace cardinality; worker is chosen but untested until the first job;
audit retention/pseudonymization procedure; support-access (security-definer) design.
