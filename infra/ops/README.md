# Operations runbook: scanner health, backup and restore

## 1. ClamAV health (run in BOTH backend and worker)
```
docker compose exec backend python -m app.scripts.check_scanner_health [--max-age-hours 72]
docker compose exec worker  python -m app.scripts.check_scanner_health
```
It reads the signature version and date the RUNNING daemon reports (never the freshclam log), compares the date with the
threshold (default 72 h; the number is an operator choice), and runs the clean/EICAR self-test. Exit codes:
0 healthy, 1 unavailable, 2 stale or unreadable date, 3 self-test failed, 4 scanner mode is not clamd. Any non-zero means
fail closed: do not approve or import external packages until fixed. Run it on a schedule (cron / Task Scheduler / your
monitor) and alert on non-zero; no alerting platform exists in this repository, so none is wired.
Recovery: `docker compose restart clamav`, wait for `healthy`, rerun. A restart loads the newest downloaded database.

## 2. Backup and scratch restore
```
bash infra/ops/backup-restore-rehearsal.sh [OUT_DIR]
```
Backs up the database (`pg_dump -Fc`, superuser, because forced RLS hides rows from the owner role) and the `lms_files`
volume, records SHA-256, restores into a NEW scratch database and volume, compares alembic revision, every table's row count,
policy/trigger/index counts and the file-tree hash, then removes only what it created. Read-only against the source.
Take the backup BEFORE `docker compose up` of a new release (the production backend migrates at start).

Secrets are part of recovery. Store separately and securely (never in the dump): `.env` (POSTGRES/LMS_OWNER/LMS_APP passwords,
`JWT_ACCESS_SECRET`, `JWT_REFRESH_SECRET`, SMTP password), and `SETTINGS_ENCRYPTION_KEY` if set. Per-institution SMTP passwords stored
in the database are encrypted with `SETTINGS_ENCRYPTION_KEY`, or, when it is unset, with a key derived from `JWT_REFRESH_SECRET`:
restoring the database without that value leaves them unreadable. Also keep the Caddy `caddy_data` volume (certificates) if you do not want re-issuance.

Production restore order: stop backend/worker; restore secrets; restore Postgres; restore `lms_files`; start postgres, then redis,
clamav, backend (confirm `alembic current`), worker, caddy; run health, `check_scanner_health`, `register_native_datasets` (dry run).

## 3. Release manifest
`bash infra/ops/release-manifest.sh > manifest.txt` lists Git head, every changed file with SHA-256, tree digests, migration head, native package digests and
registrations, required production variables, worker command, image ids and scanner version; the final `MANIFEST-SHA256` is stable across runs on an unchanged tree.
Deployment steps: `docs/PRODUCTION_DEPLOYMENT_RUNBOOK.md`.
