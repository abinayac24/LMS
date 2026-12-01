# AgnoHire Institution LMS & Student Platform

Multi-tenant institution LMS. Stack: React + TypeScript + Vite + shadcn/ui + Tailwind (frontend), Python + FastAPI + Pydantic (backend), PostgreSQL with forced Row-Level Security, Redis, ARQ workers, Docker Compose.

## Layout

```
backend/    FastAPI app, Alembic migrations, ARQ worker, pytest suite
frontend/   React + Vite SPA (Staff shell: Admin/Faculty, Student shell)
infra/      Postgres init scripts (DB roles)
docker-compose.yml
.env.example
```

## Quick start

```
copy .env.example .env
docker compose up --build
```

- API: http://localhost:8000/api/v1/health (docs at `/api/v1/docs`, disabled in production)
- Web: http://localhost:5173

`docker compose up` runs `alembic upgrade head` and the permission-catalogue seed automatically.
Demo data (development only, refuses to run in production):
`docker compose exec backend python -m app.scripts.seed_demo`
creates tenant `demo` (send `X-Tenant-Slug: demo`, or use host `demo.lms.localhost`) with
`admin@demo.edu`, `faculty@demo.edu`, `student@demo.edu` (password printed by the script).

Note: the `worker` service (ARQ) is wired in a later phase and exits until then.

## Tests

```
# unit tests (no services needed)
docker compose run --rm --no-deps backend pytest -q tests --ignore=tests/integration

# integration tests: real PostgreSQL (database lms_test, rebuilt by the suite) + Redis db 15
docker compose up -d --wait postgres redis
docker compose run --rm --no-deps -e RUN_DB_TESTS=1 -e ENV=test \
  -e DATABASE_URL=postgresql+asyncpg://lms_app:lms_app_dev_password@postgres:5432/lms_test \
  -e MIGRATION_DATABASE_URL=postgresql+asyncpg://lms_owner:lms_owner_dev_password@postgres:5432/lms_test \
  -e REDIS_URL=redis://redis:6379/15 backend pytest -q tests
```

If your Postgres volume predates `lms_test`, recreate it (`docker compose down -v`) so the init script runs.

## Tenancy and security (summary)

- Tenant is resolved server-side (host, or `X-Tenant-Slug` in development only) and must match the JWT.
- Every tenant table: `tenant_id`, composite FKs, `FORCE ROW LEVEL SECURITY`.
- Runtime DB role `lms_app` is non-owner with no BYPASSRLS; migrations run as `lms_owner`.
- Authorization is enforced in the backend (RBAC + scopes + resource policies). Frontend nav is cosmetic.
