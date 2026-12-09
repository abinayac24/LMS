# Pre-import readiness report: Python Fundamentals

Date: 2026-12-01. Package: `dist/python-fundamentals-agnohire-course-package-v1.0.zip`, SHA-256 `6018675c5bd8db525ff3479df0f788f9b8dfb8ec042ba5e5b26b4f7db56d5cfd` (unchanged).

Basis: reading code, compose files and `docker inspect` of running containers. **Nothing was executed against any database.** No import job, course, upload, migration, user or permission was created or changed. `.env` was read (secrets masked) and not modified. Passwords are not shown anywhere below.

## Verdict

**NOT READY for database-backed validation or import.** One blocker must be fixed first: the running worker and the running backend point at different databases (section 1.2). Decisions D1 to D4 in section 7 also need your answer.

---

## 1. Database environment identification

### 1.1 Configuration sources

| Item | Value | Source |
|---|---|---|
| Runtime role (`lms_app`) URL | `DATABASE_URL`, default `postgresql+asyncpg://lms_app:***@postgres:5432/lms` | `docker-compose.yml` line 5 (`${DATABASE_URL:-...}`) |
| Owner role (`lms_owner`) URL | `MIGRATION_DATABASE_URL`, default `...lms_owner:***@postgres:5432/lms` | `docker-compose.yml` line 6 |
| Compose service | `postgres:16-alpine`, container port 5432, host `127.0.0.1:55432` (`POSTGRES_HOST_PORT`), named volume `pgdata` | `docker-compose.yml` lines 71-81 |
| Database name | `lms` (`POSTGRES_DB`); test database `lms_test`, created once by `infra/postgres/init/01-roles.sql` | compose, init script |
| `.env` values (masked) | `DATABASE_URL=...lms_app:***@postgres:5432/lms`, `MIGRATION_DATABASE_URL=...lms_owner:***@postgres:5432/lms`, `REDIS_URL=redis://redis:6379/0`, `ENV=development`, `DEV_TENANT_HEADER_ENABLED=true`, `VITE_DEV_TENANT_SLUG=demo` | `.env` |
| Production | `docker-compose.prod.yml` requires `DATABASE_URL` and `MIGRATION_DATABASE_URL` (no defaults), own `pgdata` volume | `docker-compose.prod.yml`, `GO_LIVE.md` |

### 1.2 What the containers actually use (read from `docker inspect`, passwords masked)

| Container | Host | Port | Database | Role | Redis |
|---|---|---|---|---|---|
| `agnohire-lms-backend-1` (the API) | `postgres` (compose service) | 5432 | `lms` | `lms_app` / `lms_owner` | `redis:6379/0` |
| `agnohire-lms-worker-1` (runs the import jobs) | **`192.168.9.177`** | 5432 | **`server`** | **`lms_server_app` / `lms_server_owner`** | `redis:6379/0` |

**Blocker.** The API and the worker use different databases, and the worker's value matches neither `.env` nor the compose default. The worker container was started about 23 minutes before the check (the backend 54 minutes before), so it was recreated with different values, probably through shell environment variables, which override `.env` in compose. I did not determine where the values came from.

What this would do if you uploaded a package now:
- The API writes the `content_imports` row to the local `lms` database and enqueues the job in Redis (`redis:6379/0`, shared by both).
- The worker binds the tenant on the **`server`** database and looks the row up there. It would not find it and would end the job as `not_found` without any error shown to the user. The package would stay `uploaded`.
- If the same tenant id happened to exist on both databases, the result would be even less predictable.

Whether the `server` database exists, has the schema or holds a matching tenant is unknown. I made no connection. This also confirms that the "use the server database hereafter" instruction from earlier has not been applied to the backend, and has been applied to the worker only.

The shared file volume is consistent: both containers mount `agnohire-lms_lms_files` at `/srv/var/storage`.

### 1.3 Development, test and staging intent

- **Development:** compose `postgres`, database `lms`, `ENV=development`.
- **Test:** database `lms_test` on the same server; the integration suite drops and rebuilds it and refuses any other name. It needs `RUN_DB_TESTS=1` and Redis db 15. It must never be pointed at the server database.
- **Staging:** no staging configuration exists in the repository (`ENV` accepts `staging`, but there is no compose or env file for it).
- **Production:** `docker-compose.prod.yml` with a fresh database (`GO_LIVE.md`).
- **Other containers on this machine** (not part of this compose project; not inspected): `lms-ah-postgres-1` (host port 5433), `agnohire-postgres` (5435), `agnohire-pgbouncer` (6432), and Redis instances. Ports and names suggest other stacks. Confirm none of them is the intended target.

---

## 2. Target institution requirements

- **How the institution is identified:** the tenant comes from the request host (`tenant_domains`, or `{slug}.BASE_DOMAIN`) or, in development only, the `X-Tenant-Slug` header (`DEV_TENANT_HEADER_ENABLED=true`, `ENV` must not be production). It is never taken from a body, a package or a job payload. The JWT `tid` must match. The frontend dev default is slug `demo` (Demo University, demo data). Choose the real target institution explicitly.
- **The institution must be `active`:** `JobAuthorization.start` refuses a non-active tenant (`TENANT_INACTIVE`) and the job is skipped, leaving the package untouched.
- **Does `PYF-101` exist?** Course codes are stored upper-case (`code.strip().upper()`) and are unique per institution (`uq_courses_tenant_code`, case-insensitive in effect because of the upper-casing). A duplicate fails at the import step with `COURSE_CODE_EXISTS`. Two ways to check, both read-only and **not run**:
  1. API, as an institution-wide admin: `GET /api/v1/courses?q=PYF-101` (searches title and code). A scoped user sees only courses in scope, so a "not found" from a scoped user proves nothing.
  2. SQL as the schema owner, after approval, in a read-only transaction with the tenant bound: `SELECT id, code, title, status FROM courses WHERE upper(code) = 'PYF-101';`
  Archived courses also hold their code.
- **Optional fields:** the package has no `categoryCode`, department or campus, so the draft course has no category, department or campus. Course placement can be set afterwards by a user with `course.create`.

## 3. Import permission requirements

| Requirement | Detail |
|---|---|
| Upload, list, get, validate, delete package | `course.create` (`import_packages.py`, `_PERM = P.COURSE_CREATE`) |
| Start the import | `course.create` and `course.content.manage` (checked in the endpoint and again in the worker) |
| Worker job, validation | re-checks `course.create` at start and before every chunk |
| Worker job, import | re-checks `course.create` and `course.content.manage` |
| Publish the result (later) | `course.publish`, a separate human step |
| Account | tenant member, active membership and user, and **must not still owe the first-login password change** (`must_change_password` is refused in `job_context`) |
| Ownership | a package belongs to the user who uploaded it; only that user can list, validate, import or delete it (`created_by == ctx.user_id`). Another admin cannot continue it |

Who holds these (from `system_roles.py`):
- **Institution Admin:** every permission, tenant-wide. Can do the whole workflow including publish.
- **Academic Admin:** all of `_COURSE_MANAGE` (create, content manage, publish). Tenant-wide. Can do the whole workflow.
- **Department Head:** `course.create` and `course.content.manage`, but **no `course.publish`**, and scoped to a department. **Restricted:** `create_course` checks placement scope, and a package cannot name a department, so a scoped role fails with `IMPORT_PERMISSION_DENIED` (a retryable code, but retrying cannot succeed without a change to the user's role).
- **Campus Admin, Faculty, Course Instructor, Trainer, students:** do not hold `course.create`, so they cannot upload packages. Students are never allowed.
- **Platform administrators** are not tenant users and cannot import.

So the importing user should be an institution-wide Institution Admin or Academic Admin of the target institution, with an activated password. I did not look up or create users.

## 4. Exact import workflow (as implemented)

All paths are under `/api/v1`, all need a signed-in staff user of the target institution (send `X-Requested-With`-style headers only where the auth endpoints require it; the endpoints below are ordinary authenticated calls with the bearer token). **There is no frontend screen for imports** (no import page exists under `frontend/src`); the workflow is API-only today.

| Step | Call | What happens |
|---|---|---|
| 1. Upload package | `POST /import-packages?filename=<name>.zip`, raw ZIP bytes as the body | Row `uploading` is committed, then bytes stream to `tenants/<tenant>/lms/imports/<import_id>/package.zip`. Checks: `.zip` name, size cap (`IMPORT_MAX_PACKAGE_MB`, default 200), non-empty, `PK` magic. Row becomes `uploaded` with size and SHA-256. Audit `lms.import_package.uploaded`. Returns 201 with the import record. |
| 2. Import record | the same response; `GET /import-packages` and `GET /import-packages/{id}` | Status lifecycle: `uploading`, `uploaded`, `validating`, `ready`, `importing`, `completed`; `failed`; `deleted`. Compare the stored `sha256` with `6018675c…5cfd` here. |
| 3. Full `run_validation` | `POST /import-packages/{id}/validate` | Returns 202 and enqueues ARQ job `validate_import_package`. The worker claims the row, re-authorises, inspects the ZIP, parses the manifest, cross-checks, extracts to `.../staging/files/...` in chunks (re-authorising before each chunk), and sets `ready` with a report and manifest digest. Audit `lms.import_package.validated`. |
| 4. Review validation | `GET /import-packages/{id}` | `status` (`ready` or `failed`), `report` (counts, `errors`), `errorCode`, `errorMessage`, `manifestSha256` (expected `896b24a4454946e3b37e1c0069815e71ccf43f7f4c963444ca6efd5730a99a0f`). Expected counts: 10 modules, 30 sections, 67 lessons, 20 file resources, 10 link resources, 88 entries. |
| 5. Authorize import | `POST /import-packages/{id}/import` | The explicit approval step. It needs `course.content.manage` too. Only a `ready` package is accepted (else 409 `IMPORT_STATE`). Repeating the request while running or completed is harmless. Enqueues `import_course_job`. |
| 6. `import_course` | worker job `import_course_job` | Claims the row, re-checks the staged manifest hash, creates the course, then modules, sections, lessons and drafts in manifest order, copying staged files into course files. It commits and re-authorises every 20 lessons (or 5 minutes). On success: status `completed`, one summary audit row `lms.course.imported` and one outbox event. The course is created as a **draft**. Expected warning: `PACKAGE_METADATA_NOT_STORED`. |
| 7. Review the draft | `GET /courses?q=PYF-101`, `GET /courses/{id}`, `GET /courses/{id}/outline`, lesson previews `GET /courses/{id}/lessons/{lid}/preview` | The UI route `/app/lms/courses/:courseId/content` (Course Builder, opened from the course list menu) shows the draft. Nothing is published; publishing a lesson needs a human with `course.publish` (and document lessons only publish once their primary file is attached, which the import does). |

Other endpoint: `DELETE /import-packages/{id}` removes the stored package and any staging (refused with `IMPORT_IN_PROGRESS` while running).

Audit trail (readable via the institution audit page or `GET /institution/audit`, permission `audit.read`):
`lms.import_package.uploaded`, `.validated`, `.validation_failed` (outcome `failed`, with the code), `.deleted`, and `lms.course.imported` (counts per created type, import id, course id; one row instead of hundreds). A permission refusal inside a job writes `auth.permission_denied`.

## 5. Safety review

- **Which database receives the import?** The one the **worker** is connected to, because the worker performs both the validation and the course creation. Today that is `192.168.9.177:5432/server` (role `lms_server_app`), while the API would write the package record to local `lms`. The target must be a single database, chosen by you (D1).
- **RLS and tenant boundaries:** preserved by design. Every job binds the tenant before reading (`bind_tenant`), the tenant id comes from the authenticated request that enqueued it, forced RLS applies to `lms_app`, and a forged tenant id finds no row. Course creation uses the normal services, so composite foreign keys apply. Nothing here needs `lms_owner` at runtime.
- **Storage destination:** the `lms_files` volume (`agnohire-lms_lms_files`, mounted at `/srv/var/storage` in backend and worker, local disk, single host). Package: `tenants/<tenant>/lms/imports/<import_id>/package.zip`; staging: `.../staging/files/<path>`; final course files `tenants/<tenant>/lms/files/<file_id>`. Staging is purged after success. If the server database is used while files stay on this machine's volume, database rows (on the server) and files (on this machine) live on different hosts and must be backed up together.
- **Failed imports and retries:** a failure rolls back uncommitted work, deletes only the partial draft course this import created (and only if it is a draft, has no published content and was created by the importing user), and marks the package `failed` with a stable code and one failure audit row. Retryable import codes: `IMPORT_INTERNAL_ERROR`, `IMPORT_AUTHORIZATION_LOST`, `IMPORT_STORAGE_ERROR`, `IMPORT_PERMISSION_DENIED`, `COURSE_CODE_EXISTS`. Retry calls the same `/import` endpoint; staging is kept and the retry restarts from scratch, so no duplicate content. Transient validation failures (`INTERNAL_ERROR`, `AUTHORIZATION_LOST`, `STORAGE_ERROR`) can be retried through `/validate`. A suspended institution is skipped and the package stays as it was. A stale claim older than 30 minutes can be taken over.
- **Duplicate course code:** fails the import with `COURSE_CODE_EXISTS` (path `$.course.code`) and creates nothing. The code is fixed inside the package, so a retry cannot succeed until the existing course's code is freed or the package is rebuilt with a different `course.code` (a new ZIP with a new hash; the original stays unchanged).
- **Nothing is published** by upload, validation or import.

## 6. Backup and recovery requirements

**What exists:** no backup or restore script in the repository. The only written requirements are in `GO_LIVE.md` (back up `lms_files` together with the database, taken at the same time; previews can be rebuilt) and the migration README (rehearse on a restored copy of the development database). The Postgres data is in the Docker volume `agnohire-lms_pgdata`; nothing schedules backups.

**Required before the first database-backed step (not performed here):**
1. A consistent backup of the **target** database. For a Docker Postgres: `pg_dump` in custom format (`-Fc`) as the owner, with the `lms_owner`/`lms_app` roles noted (roles are not in a database dump; `pg_dumpall --roles-only` or a recreated role script is needed for a full restore). For the server database this is a server-side backup that you or its administrator must take; I cannot and did not touch it.
2. A copy of the `lms_files` volume taken at the same time, for example a tar of the volume contents.
3. A record of the pre-import state: row counts of `courses` and `content_imports` for the target tenant, so the result can be compared.
4. A restore rehearsal on a throw-away database, as done for migration `0011b`.

**Recovery of a failed or unwanted import (existing mechanisms):** a failed import cleans up its own partial draft. A completed draft course can be removed with `DELETE /courses/{id}` only while it has no published content (a published course must be archived instead). The package record and its files are removed with `DELETE /import-packages/{id}`. Audit rows and outbox events are append-only and remain. Any other rollback means restoring the backups from step 1 and 2.

## 7. Decisions needed from you

- **D1. Target database.** Which single database should the API and the worker use: the local compose `lms`, or the server `server` at `192.168.9.177`? Then the backend and the worker must be configured the same way, by you, in `.env` (I will not modify `.env` and I do not need the credentials).
- **D2. Is the server `server` database migrated and does it hold the target institution?** I did not connect, so I do not know. Migrations must be run on it by its owner, separately and with your approval, if it is empty.
- **D3. Target institution and importing user** (an activated Institution Admin or Academic Admin; not Department Head).
- **D4. Backups** of the target database and `lms_files` (section 6), and who takes them.
- Also: licence and copyright holder (earlier open item), and whether `PYF-101` is free (checked in section 2 after approval).

## 8. Pre-import checklist

| # | Item | Status |
|---|---|---|
| 1 | Package validates with the application's own functions (0 errors), hash `6018675c…5cfd` | Done |
| 2 | One database for API and worker | **Blocked (section 1.2)** |
| 3 | Target database schema and tenant exist | Unknown |
| 4 | Target institution chosen and active | Open (D3) |
| 5 | Importing user is institution-wide and activated | Open (D3) |
| 6 | `PYF-101` not present in the target institution | Not checked (needs read access after approval) |
| 7 | Backup of database and `lms_files`, rehearsal | Open (D4) |
| 8 | Worker running with the shared `lms_files` volume | Yes (both containers mount the same volume) |
| 9 | Licence decision | Open |
| 10 | Explicit approval for database-backed validation, then a separate approval for the import | Awaiting you |

**Stopped here.** No database-backed validation or import will run until you approve it.
