# Go-live checklist: giving AgnoHire LMS to a customer

A customer never receives the development database. They get a NEW empty database created by the
migrations. Nothing in the development database (Demo University, demo users, test records) is
copied, and nothing there has to be deleted.

## What a fresh install contains

Only what the product needs to run:

- the schema and the permission catalogue (migrations + `seed_reference`),
- the platform administrator you create with the script (no default account exists),
- for each institution you create: three internal technical roles (Institution Admin, a baseline Staff role with no data access, Student) and one empty institution profile. No other predefined role is created; customers build their own roles.

It contains NO campuses, departments, qualifications, programs, academic years, semesters, batches,
sections, calendar events, staff, faculty, trainers, students or custom roles. The customer creates
those. `seed_demo` is never run automatically and refuses to run unless `ENV` is `development` or
`test`.

## Steps

1. **New database, new volumes.** Use `docker-compose.prod.yml` on the production server with its
   own Postgres volume. Do not restore a development backup or reuse the development volume.
2. **Production environment** (`.env.production.example`): `ENV=production`, real secrets, real SMTP,
   `COOKIE_SECURE=true`, `LOGIN_URL_TEMPLATE` and `STUDENT_LOGIN_URL_TEMPLATE` set to the public
   addresses, `CORS_ORIGINS` limited to those addresses.
3. **Start** the stack. Migrations run automatically (`alembic upgrade head`) and the permission
   catalogue and system roles are synced.
4. **Create the first Platform Administrator** (prompts for a password; nothing is hard-coded):
   `docker compose -f docker-compose.prod.yml exec backend python -m app.scripts.create_platform_admin --email <you> --name "<name>"`
5. **Check the install is clean** (read-only):
   `docker compose -f docker-compose.prod.yml exec backend python -m app.scripts.check_clean_install`
   It must end with `OK: no demo institution or demo accounts.`
6. **Create the customer's institution** in the Platform Admin screen. Their administrator gets the
   invitation email and chooses their own password.
7. **Do not** run `seed_demo`, import a dev dump, or set `VITE_SHOW_DEMO_HINT` in a production build.

## Existing development databases

Migration 0009 (applied by the normal startup) removes the old seeded qualifications and unused predefined
roles from every institution. Demo records without a seed marker (campuses, departments, programs, ...)
are left alone; removing a demo institution is a separate, backed-up, reviewed step.

## Uploaded learning resources (Sprint 1C)

- Files and cached document previews live on the `lms_files` Docker volume (mounted at
  `/srv/var/storage` in the backend; `STORAGE_BACKEND=local`). Object storage (S3/MinIO) is not built yet,
  so this is a single-host setup: all backend workers must see the same volume.
- **Back up `lms_files` together with the database**, taken at the same time. Database rows point at
  files by id; restoring one without the other leaves missing or orphaned files. Cached previews
  (`tenants/<id>/lms/previews/`) can be rebuilt and need not be restored.
- The backend image includes LibreOffice (converts Word/PowerPoint/Excel to PDF for in-app preview). The
  first build takes longer and the image is several hundred MB larger.
- Caddy caps upload-part requests at 16 MB (`Caddyfile.prod`); parts are 8 MB by default
  (`LMS_UPLOAD_PART_MB`). If you raise the part size above 16, raise the cap too.
- Limits: `LMS_MAX_DOCUMENT_MB` (50), `LMS_MAX_VIDEO_MB` (500). Per-institution quotas do not exist yet.

## Moodle dataset governance and malware scanning (added 8 Dec 2026)

Read `docs/MOODLE_INTEGRATION_READINESS.md` sections 19-21 before deploying a release that contains migrations 0022/0023.
They add the `clamav` service, the governance tables and the quarantine lock. The production backend runs
`alembic upgrade head` when it starts, so **the database backup in section 21.4 must exist before the backend is started**.
Real Moodle compatibility and production readiness of the Moodle integration are not claimed; see the same document.

## Production authorization pack (8 Dec 2026)
Before the first production start read `docs/PRODUCTION_DEPLOYMENT_RUNBOOK.md` (owner decisions, host checklist, ordered runbook).
Two required production settings that the older steps above do not mention: `SETTINGS_ENCRYPTION_KEY` (Fernet key protecting
database-stored secrets; back it up with the database) and `LMS_OWNER_PASSWORD` / `LMS_APP_PASSWORD` (applied to the database roles on first initialisation by `infra/postgres/init/02-role-passwords.sh`).
