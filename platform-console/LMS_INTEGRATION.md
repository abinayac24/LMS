# How this copy of `superadmin_module` is wired into the LMS

This folder is the reference **superadmin_module** project (UI, styling, 18-module sidebar, the five built
modules) copied in and adapted. It runs as the **Super Admin console on port 5172**. It is *not* merged into
`../backend` or `../frontend`: those use other Python / React / router versions and have same-named packages with
different code.

## Running it
Everything is in `../docker-compose.yml` (services `platform-portal` 5172, `platform-api` 8011, `platform-worker`,
`platform-redis`; tools `platform-migrate` and `platform-bootstrap` under profile `tools`). Secrets are in
`./.env` (git-ignored; the LMS `PLATFORM_SERVICE_KEY` must equal `AGNOHIRE_LMS_SERVICE_KEY` here).

First time on a database:
1. `psql -d lms -v migrator_pw=... -v app_pw=... -v platform_pw=... -v auth_pw=... -f backend/platform_schema/bootstrap_roles.sql`
   (as the Postgres superuser; creates roles `agnohire_*` and schema `platform`; idempotent)
2. `docker compose --profile tools run --rm platform-migrate upgrade head`
3. `docker compose --profile tools run --rm platform-bootstrap` (one-time link for the first Super Admin; `--reissue`)

## Data
* Own schema `platform` in the LMS Postgres: users, user_credentials, auth_sessions, refresh_tokens, roles, permissions,
  role_permissions, role_assignments, invitations, audit_events, email_settings, customer_profiles (the reference's, trimmed
  from its 19 tables) + `organization_profiles`. Chain: `backend/platform_schema` (p0001-p0004).
* Dropped from the reference (Soon modules / replaced by LMS tenants): organizations, workspaces, institutions,
  organization_memberships, workspace_memberships, role_templates, role_template_permissions.
* An organization is an LMS tenant. This app never reads or writes `public`; it calls the LMS through
  `backend/app/platform_admin/lms_client.py` (`/api/v1/internal/console/*`, shared secret).

## Changes to the reference code (everything else is unchanged)
Backend: `core/config.py` (lms_* / institution_accept_url settings), `audit/writer.py` (two allow-listed audit keys),
`api/v1/auth.py` (`/me` has no org/workspace lookups), `api/v1/router.py` (workspace routes not mounted),
`api/v1/platform_{organizations,dashboard,invitations}.py` (max_workspaces -> max_campuses, platform-only invitations),
`invitations/service.py` (platform scope only), `platform_admin/{organizations,dashboard}.py` (rewritten on the LMS link).
New: `platform_admin/{lms_client,institution_mail}.py`, `platform_schema/`, `scripts/smoke_five_modules.py`.
Frontend: `api/platform.ts`, the organization pages and the dashboard (Workspaces -> Campuses, no Delete).

## Not done
* The reference's own `backend/tests` still target its old 19-table schema (not run here).
* `docker-compose.yml` / `docker-compose.lms.yml` in this folder are the reference's standalone setups and are no longer
  used; the LMS compose runs the services.
* Placeholder ("Soon") modules have no backend, as in the reference.
