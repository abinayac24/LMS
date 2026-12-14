# AgnoHire LMS - Workspace Rules & Instructions

Binding instructions for Antigravity operating within `d:\AgnoHire-LMS`.

## 1. Locked Stack Discipline
- **Frontend:** React 19, TypeScript, Vite, Tailwind CSS v4, shadcn-style components (hand-copied into `components/ui/` from unified `radix-ui`), TanStack Query.
- **Backend:** Python 3.13, FastAPI, SQLAlchemy 2 (Core / SQL-first, no ORM models), psycopg 3, Alembic.
- **Data & Cache:** PostgreSQL 17 with forced Row-Level Security (RLS), Redis.
- **Architecture:** REST under `/api/v1/`, OpenAPI / Swagger, modular monolith.
- **Rule:** Never add, replace, or upgrade any dependency without explicit user approval stating reasons, options, and recommendations. Flag every compiled binary or extension immediately.

## 2. Tenant Isolation & Security Boundary
- The **workspace** is the primary security and data isolation boundary.
- Never weaken tenant isolation, never trust client-supplied organization or workspace IDs, and never disable or bypass RLS for any database role.
- Organization membership grants **no** implicit workspace data access.
- Every workspace-scoped table requires composite foreign keys `(workspace_id, organization_id) -> workspaces(id, organization_id)` and forced RLS policies asserting both `app_workspace_id()` and `app_organization_id()`.
- Four restricted database roles: `agnohire_migrator` (DDL), `agnohire_app` (tenant DML, no DELETE), `agnohire_platform` (metadata only), `agnohire_auth` (login/sessions/invitation accept).

## 3. Plan-and-Approval Workflow
- Present a clear, concise plan and **WAIT for user approval** before making significant changes.
- Small, explicitly authorized fixes may proceed directly.
- Distinguish strictly between: implemented, partially implemented, missing, problems, and proposed improvements.
- **Never record an approval, decision, or test result that the user has not given or that you have not verified.** When recording one, cite where it came from.
- **If unsure whether something was approved, mark it "to confirm" instead of guessing.**

## 4. Execution & Shell Safety
- **Ask before every shell command and every install.**
- Edit files with dedicated file tools only. Never use ad-hoc shell scripts (`sed`, bash loops) to mutate code.
- **Never edit or print `.env`** or any secret, key, token, or password.
- Run one test container at a time because tests share Redis database 15.

## 5. Environment & Execution Boundary
- To comply with Windows Application Control (WDAC/AppLocker), the backend, migrations, and backend tests **must run inside Docker containers** (`docker compose`). Do not attempt to bypass local security policies.
- Run frontend checks from PowerShell using check-only forms (`npx prettier --check src`, `npm run lint`, `npm run typecheck`, `npm test`, `npm run build`).

## 6. Testing Discipline
- **Never loosen an assertion or bump a timeout** to make a test pass. Fix the underlying root cause.
- Never claim anything is implemented or passing unless verified by running the actual test suite or reading the actual source code.

## 7. Version Control Boundary
- **Commit nothing** unless explicitly instructed by the user. Keep working tree modifications uncommitted.

## 8. Dev Database Sanctity & Zero Automated Records
- **Strict Prohibition:** You must never create an organization, user, invitation, or any other record in the developer's development database, and you must never call the platform API on behalf of the developer.
- **No Automated Creation:** No code in the repository may create organizations automatically. This includes seeds, fixtures, application startup hooks, lifespans, Alembic migrations, and "demo data".
- **Origin of Organizations:** Organizations may only be created when the developer manually submits the Create Organization form in the browser UI or explicitly calls the API themselves.
- **Tests Scope:** Automated tests must create data only in throwaway test databases (`agnohire_test_*`) created and torn down within the test run, never in the development database.
- **Architectural Enforcement:** Any migration, script, or application module (outside the explicit allow-list of `app/platform_admin/organizations.py`, `scripts/seed_test_tenants.py`, and `tests/`) that attempts to insert into `organizations` will fail the test suite.

