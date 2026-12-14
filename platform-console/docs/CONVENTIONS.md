# Conventions

## API
- All routes live under `/api/v1/`. Tenant routes: `/api/v1/workspaces/{workspace_id}/...`;
  platform routes: `/api/v1/platform/...` (ADR-0007). Breaking changes need `/api/v2/`.
- OpenAPI JSON: `/api/v1/openapi.json`; Swagger UI: `/api/v1/docs` (switch off with
  `AGNOHIRE_DOCS_ENABLED=false`).
- Success: `{"success": true, "message", "data", "meta": {"request_id", ...}}`.
  Error: `{"success": false, "message", "error": {"code", "details": []}, "meta": {"request_id"}}`.
  Build them with `app/core/responses.py`; raise `AppError` (`app/core/exceptions.py`) for expected
  errors. Never put exception text, stack traces, SQL or request input into a response.
- Every response carries `X-Request-ID`. A valid inbound id (8-64 chars of `A-Za-z0-9-`) is kept;
  anything else is replaced. Logs are JSON and include `request_id`.
- Pagination: `?page=1&page_size=20` (max `AGNOHIRE_MAX_PAGE_SIZE`, default 100); meta has `page`,
  `page_size`, `total`, `total_pages`. Use `PageDep`.
- Sorting/filtering: `sort_by`, `sort_order=asc|desc`, plus named filters. Every endpoint declares an
  allow-list and calls `resolve_sort` / `validate_filters`; client names never reach SQL directly.
- Not yet implemented (Phase 1): auth, tenant context, rate limiting, idempotency keys, audit logging.

## Backend code
- Python 3.13, full type hints (`mypy --strict`), Pydantic schemas for all inputs.
- Layers: API controllers (thin) -> services (business logic) -> repositories (all DB access).
- Configuration only via `AGNOHIRE_*` environment variables (`app/core/config.py`); required values
  have no defaults. No secrets in the repo.
- Never trust a client-supplied organization_id or workspace_id.
- Every schema change is an Alembic migration; RLS policies are SQL inside migrations. EVERY table
  needs ENABLE + FORCE ROW LEVEL SECURITY and a policy, unless it is on the exempt list in
  `scripts/check_rls_coverage.py` (CI enforces this; new tables are covered by default).
- New tenant table checklist (ADR-0019): `organization_id` + `workspace_id` NOT NULL; composite FK
  `(workspace_id, organization_id) -> workspaces(id, organization_id)`; immutability trigger
  (`prevent_column_change`) and `touch_row`; partial unique indexes `WHERE deleted_at IS NULL`;
  policies for the app role that mention `app_workspace_id()` AND `app_organization_id()` (USING +
  WITH CHECK); explicit platform policy only if it is metadata; least-privilege grants (no DELETE,
  soft delete). Do NOT add organization-context read branches to tenant-data tables (ADR-0018).
- Database access: tenant requests use `tenant_session(TenantContext(...))` only; platform services
  use `platform_session()` after authorizing the caller. Never connect the app as a superuser or the
  migrator. Migrations run as `agnohire_migrator` (`AGNOHIRE_MIGRATION_DATABASE_URL`).
- Tests: add the new table to `tests/db/helpers.py::RLS_TABLES` and to the isolation matrix. A table
  only the platform role may touch (`email_settings`) also goes in `PLATFORM_ONLY_TABLES`, so the app
  role loops skip it, and in the auth role's forbidden list.
- Secrets that must live in the database (the SMTP password, ADR-0041) are encrypted with
  `core/secret_box.py` before they are stored. They are write-only: no response, log line or audit
  event carries them, and a response says only whether one is set. Their key is an `AGNOHIRE_*`
  environment value, never a database value. A test must assert the secret is absent from responses
  and audit events.
- Anything the server connects to at an administrator's request (a mail host) needs target limits
  (`mail/targets.py`): fixed ports and no loopback or link-local addresses outside local and test.
- Tests for everything built. Lint: `ruff`; types: `mypy`; tests: `pytest`.

## Frontend
- React + TypeScript + Tailwind v4 + shadcn/ui. Arctic tokens come from CSS variables in
  `src/styles/globals.css`; use semantic classes (`bg-primary`, `text-danger`), never raw hex.
- API calls live in `src/api/`, not in presentation components.
- Forms are conventional (sections, inline validation, two columns where sensible). No wizards.
- A secret field is write-only: never prefilled, a hint says "a password is saved" and empty means
  keep it, and the form is rebuilt from the server's answer after a save so the typed value is gone.
  A message that must survive a reload of the page's data goes in a toast, not in the form.
- Provide loading, empty, error and success states; accessible controls.
- Permission-based visibility is cosmetic only; the backend enforces everything.

### Shared Component Catalogue (`frontend/src/components/shared/` & `routes/guards.tsx`)
- `DataTable` (`DataTable.tsx`): Server-paginated, sortable table with URL-synced search and filter state; enforces allow-listed sorts and pagination boundaries.
- `ConfirmDialog` (`ConfirmDialog.tsx`): Modal dialog for destructive or high-impact actions; enforces explicit user confirmation and optional structured reason selection before calling destructive endpoints.
- `Field` (`Field.tsx`): Standardized form input wrapper; enforces consistent accessible label linking, required-field indicators, and inline validation error presentation.
- `FormSection` (`FormSection.tsx`): Layout grouping for multi-field forms; enforces semantic grouping, section titles, and responsive two-column grid alignments.
- `KpiCard` (`KpiCard.tsx`): High-level numeric metric card with supporting detail; enforces consistent tabular numeral display and always renders zero explicitly (never hides empty metrics).
- `StatusBadge` (`StatusBadge.tsx`): Visual status indicator badge; enforces accessibility rules by always rendering semantic text alongside color (never color alone).
- `States` (`States.tsx`): `LoadingState`, `EmptyState`, `ErrorState`, and `describeError`; enforces standardized loading skeletons, empty inbox views, and safe, sanitized error descriptions with support `request_id`.
- `Notifications` (`Notifications.tsx`): Toast notification system and `useNotify` hook; enforces transient non-blocking feedback that survives page data reloads.
- `PageHeader` (`PageHeader.tsx`): Top-level page header; enforces consistent title, descriptive subtext, and breadcrumb layout across all 18 modules.
- `PermissionGate` / `RequirePermission` (`PermissionGate.tsx`, `routes/guards.tsx`): Visibility and route authorization wrappers; enforces cosmetic UI shielding based on held permissions and renders `ForbiddenPage` for unauthorized direct navigation.
