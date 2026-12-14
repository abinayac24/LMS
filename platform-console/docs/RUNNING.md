# Running everything locally

Prerequisites: Docker, Node 24+. Python 3.13 is only needed to run the backend outside Docker.

## 1. Configure
```powershell
copy .env.example .env      # then replace every CHANGE_ME (keep passwords identical in the URLs)
```
Needs a superuser password plus four role passwords (migrator, app, platform, auth; ADR-0016,
ADR-0023). The superuser (`POSTGRES_USER`, default `agnohire_lms`) exists only for bootstrap, test
setup and seeding; it is never the app, platform, auth or migrator role. If a host
port is taken, change `POSTGRES_HOST_PORT`, `REDIS_HOST_PORT` or `BACKEND_HOST_PORT` (and the port
inside the `AGNOHIRE_*_DATABASE_URL` values). `.env` is git-ignored.

## 2. Database and migrations
```powershell
docker compose up -d postgres redis      # first start creates the 3 roles (init script)
docker compose --profile migrate run --rm migrate            # alembic upgrade head (as migrator)
docker compose --profile migrate run --rm migrate downgrade base   # or any revision
```
The role bootstrap runs only on an EMPTY data volume. After pulling a change to it, or if the roles
are missing: `docker compose down -v` (deletes local data) and start again. Migrations fail with a
clear message if the roles do not exist.

**Adding the `agnohire_auth` role to an existing local database (Phase 2) without losing data:**
add `AGNOHIRE_DB_AUTH_PASSWORD` to `.env`, run `docker compose up -d postgres` (recreates the
container so it sees the new variable), then run the idempotent bootstrap once more as the
superuser: `docker compose exec postgres sh /docker-entrypoint-initdb.d/00-bootstrap-roles.sh`.
Then migrate as usual.

## 3. Backend (Docker, recommended)
```powershell
docker compose --profile app up backend      # API on http://localhost:8000, connects as agnohire_app
```
Check: `/api/v1/health`, `/api/v1/health/ready`, `/api/v1/docs`.

Lint + type check + the full test suite (including the permanent tenant-isolation suite):
```powershell
docker compose --profile test run --rm backend-test
```
The DB suite creates a throwaway database, applies every migration as the migrator, seeds tenants
A1, A2 (organization A) and B1 (organization B) with a superuser connection (test fixtures only;
`backend/scripts/seed_test_tenants.py` refuses to run unless `AGNOHIRE_ENVIRONMENT` is local/test),
then asserts as the non-superuser `agnohire_app` and `agnohire_platform` roles. With
`AGNOHIRE_REQUIRE_DB_TESTS=1` (set in compose and CI) a missing database is a failure, not a skip.

### Backend without Docker
```powershell
cd backend
py -3.13 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-dev.lock
.\.venv\Scripts\python -m uvicorn app.main:app --reload
```
Note: on machines with Windows Application Control policies, compiled packages (SQLAlchemy, mypy)
may be blocked. Use the Docker route above in that case.

## 4. Frontend
```powershell
cd frontend
npm ci
npm run dev           # http://localhost:5172, proxies /api to http://localhost:8000
```
If the backend uses another port: `$env:VITE_API_PROXY_TARGET="http://localhost:8001"; npm run dev`.

Checks: `npm run lint`, `npx prettier --check src`, `npm run typecheck`, `npm test`, `npm run build`.

Pages (react-router 7 data router): `/login` (Super Admin sign-in with password visibility toggle and OTP reset), `/accept-invitation`
(finish an invitation; reads `#token=` from the address bar and erases it), and the Super Admin
portal under `/` (redirects to `/dashboard`, with functional modules for Platform Users, Roles & Permissions,
Notification Management, and Organization Management, plus placeholders for unbuilt modules). The access token lives in module
memory only; a reload restores the session from the httpOnly refresh cookie.

### First Super Admin sign-in (local, end to end)
1. In `.env` set real values for `AGNOHIRE_BOOTSTRAP_ADMIN_EMAIL` and `AGNOHIRE_BOOTSTRAP_ADMIN_NAME`
   (the command refuses `CHANGE_ME` placeholders) and make sure the secrets exist
   (`AGNOHIRE_JWT_SIGNING_KEY`, `AGNOHIRE_INVITATION_TOKEN_KEY`). Never put a password in `.env`.
2. Database and migrations (once, then whenever migrations change):
   ```powershell
   docker compose up -d postgres redis
   docker compose --profile migrate run --rm migrate
   ```
3. Backend (leave running, terminal 1): `docker compose --profile app up backend`
   -> http://localhost:8000/api/v1/health and `/api/v1/docs`.
4. Frontend (leave running, terminal 2): `cd frontend; npm ci; npm run dev` -> http://localhost:5172.
5. Issue the one-time setup link (terminal 3):
   ```powershell
   docker compose --profile bootstrap run --rm bootstrap
   ```
   It prints `http://localhost:5172/accept-invitation#token=...&name=...` once. Open it in your
   browser, choose your password, then sign in at http://localhost:5172/login. Clear the terminal
   after copying the link.
6. A lost or expired link (before it was used): run it again with `--reissue`.

Notes: use Chrome, Edge or Firefox on `http://localhost` (they accept the `Secure` refresh cookie
there; Safari does not). The browser origin must be `http://localhost:5172` (the default allowed
origin for local development).

### Invitation emails (worker)
Invitation links are emailed by a background worker, never returned by the API. Run the worker and
configure the mail server in the portal (below):

```powershell
docker compose --profile app up -d worker
```

#### Choosing the mail server in the portal (Notification Management)
Sign in as the platform owner and open **Notification Management** (`/notifications`) to set the mail
server for real email: pick Gmail, Microsoft 365, Brevo or another SMTP server, enter the host, port,
security, username, password and sender address, save, then press **Send test email** (it goes to
your own address). Settings saved there win over the `AGNOHIRE_SMTP_*` values in `.env`, and apply to
the next email without restarting the worker. With nothing saved, no email is sent: an invitation
shows "not delivered" and can be resent once the mail server is saved.

To let the portal store a password, put an encryption key in `.env` (never commit it) and recreate the
API and worker. Generate it once:

```powershell
docker compose --profile test run --rm backend-test python -c "from app.core.secret_box import generate_key; print(generate_key())"
```

Paste the printed value after `AGNOHIRE_SETTINGS_ENCRYPTION_KEY=` in `.env`. If you lose the key, the
saved password cannot be read: enter it again in the portal. Provider notes: Gmail needs an app
password; Microsoft 365 needs SMTP AUTH allowed for the mailbox (sign-in with Microsoft OAuth is not
supported yet); Brevo needs a verified sender address.

Run ONE worker. If mail is not configured or the queue is down, invitations are still created
(`email_queued: false` in the response); resend them once mail works. The tests need a Redis
database they may flush: compose and CI set `AGNOHIRE_TEST_REDIS_URL` (database 15), never the
development data in database 0.

## 5. RLS coverage check
```powershell
docker compose --profile test run --rm backend-test sh -c 'AGNOHIRE_DATABASE_URL=postgresql+psycopg://agnohire_app:$AGNOHIRE_DB_APP_PASSWORD@postgres:5432/agnohire_lms python scripts/check_rls_coverage.py'
```
Fails if any table lacks enabled + forced RLS and a policy (except the explicit exempt list), or if
the app/platform/auth roles are superuser or BYPASSRLS. CI runs it on the migrated database.

## 6. Dependency lockfiles
Backend pins live in `requirements*.lock` (generated with `pip freeze` from `requirements*.in`);
frontend pins in `package-lock.json` (exact versions in `package.json`). Regenerate deliberately
and review the diff.

## CI
`.github/workflows/ci.yml` (GitHub Actions): backend (ruff, mypy, role bootstrap, `alembic upgrade
head`, pytest incl. the DB suite, RLS check) and frontend (eslint, prettier, tsc, vitest, build).
The workflow has not been run yet (no remote).
