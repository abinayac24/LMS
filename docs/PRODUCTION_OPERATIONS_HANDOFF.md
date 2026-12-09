# AgnoHire LMS-AH: production operations handoff

Prepared 8 December 2026 for the people who will run the first native-only production deployment.
**This is a handoff document, not an authorization.** Nothing in it has been executed on production. Do not start anything until the deployment is authorized in writing (`docs/OWNER_DECISIONS.md` section C).
Fields marked **[OWNER TO SUPPLY]** are deliberately empty: no hostname, credential, person or address has been invented. The only hostname that appears is the one already written in the repository (`lms.agnocon.com` in `infra/caddy/Caddyfile.prod` and the CORS default); confirm or replace it.
Companion documents: `docs/PRODUCTION_DEPLOYMENT_RUNBOOK.md` (14 ordered steps), `docs/OWNER_DECISIONS.md` (approval gates), `infra/ops/README.md` (scripts).

## 1. Responsible people (owner supplies)
| Role | Name | Contact (owner-supplied) |
|---|---|---|
| Deployment owner / approver | [OWNER TO SUPPLY] | [OWNER TO SUPPLY] |
| Deployment supervisor (observes every step) | [OWNER TO SUPPLY] | [OWNER TO SUPPLY] |
| Rollback operator (may stop the rollout and run the recovery) | [OWNER TO SUPPLY] | [OWNER TO SUPPLY] |
| Secret custodians (at least two) | [OWNER TO SUPPLY] | [OWNER TO SUPPLY] |
| Alert recipient (mailbox) and on-call person | [OWNER TO SUPPLY] | [OWNER TO SUPPLY] |
| Maintenance window | [OWNER TO SUPPLY] | |

## 2. Production host requirements
* 64-bit Linux host with Docker Engine and Compose v2 (all evidence was produced with Docker 29.9.3 / Compose 5.7.0 on the development machine).
* RAM: at least 4 GB free for the stack plus 3 GB reserved by ClamAV (`mem_limit: 3g`, 300 s start period); CPU and disk sizing is the operator's call (uploads, database and ClamAV definitions grow).
* Inbound 80/tcp, 443/tcp and 443/udp reachable from the internet; DNS A/AAAA for the production hostname pointing at the host.
* Outbound HTTPS to the ClamAV mirrors (definition updates) and to the ACME certificate authority.
* The release checkout on the host at the approved tag. The backend mounts `./datasets` read-only: the native packages come from this checkout, so it must be complete and unmodified (their SHA-256 values are printed by `register_native_datasets`).
* Hostname(s): **[OWNER TO SUPPLY]** (the repository contains `lms.agnocon.com`). `Caddyfile.prod` serves only that one name; any further institution hostname needs its own DNS record and Caddy entry.
* Containers publish no ports except Caddy (80/443). PostgreSQL, Redis and ClamAV are reachable only on the internal compose network.

## 3. Environment variables (names only; values supplied by the owner in the host's `.env`, never committed, never pasted into chat or tickets)
Copy `.env.production.example` to `.env` on the host and fill it. Required (compose refuses to start without them): `POSTGRES_PASSWORD`, `LMS_OWNER_PASSWORD`, `LMS_APP_PASSWORD`, `DATABASE_URL`, `MIGRATION_DATABASE_URL`, `JWT_ACCESS_SECRET`, `JWT_REFRESH_SECRET`, `ACME_EMAIL`.
Required by policy (decision 10): `SETTINGS_ENCRYPTION_KEY`. Should be reviewed: `CORS_ORIGINS`, `BASE_DOMAIN`, `COOKIE_DOMAIN`, `LOGIN_URL_TEMPLATE`, `MAIL_FROM`, SMTP settings (`SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_STARTTLS`, `SMTP_USE_SSL`).
Fixed by the initial profile: `MALWARE_SCANNER=clamd` (never `disabled`), `MALWARE_CLAMD_HOST=clamav`, `MALWARE_CLAMD_PORT=3310`, `DATASET_CLASSIFICATION_STRICT=false`.
Rules: secrets at least 32 characters, no placeholders (the backend refuses weak or placeholder JWT secrets in production); the access and refresh secrets must differ; database passwords must be URL-safe or percent-encoded inside the two URLs. Verify without printing values: `docker compose -f docker-compose.prod.yml config -q` (renders and validates, starts nothing).

## 4. Database credentials and roles
* `postgres` (superuser, `POSTGRES_PASSWORD`): used only for administration and backups; the application never uses it.
* `lms_owner` (`LMS_OWNER_PASSWORD`): runs the migrations; not superuser; subject to forced row-level security.
* `lms_app` (`LMS_APP_PASSWORD`): the runtime role; not superuser, no BYPASSRLS.
* On first start with an EMPTY data volume, `infra/postgres/init/01-roles.sql` creates the roles and `02-role-passwords.sh` sets the real passwords from the two variables. This runs only once per data directory. If a data volume already exists, set the passwords by hand as `postgres` and keep both URLs consistent.
* Verify after first start (without printing passwords): both URLs connect; the development passwords (`lms_*_dev_password`) are refused.

## 5. Encryption key: generation and custody (decision 10)
* Purpose: encrypts stored SMTP passwords and queued student credentials. Without the key those values are unreadable (logged as `SETTINGS_SECRET_UNDECRYPTABLE`; the system fails safe).
* Generation (by the secret custodian, on a trusted machine, once): `python -c "from cryptography.fernet import Fernet;print(Fernet.generate_key().decode())"`. Claude does not generate, see or store it.
* Custody: stored in the organisation's secret store; at least two custodians; a sealed offline copy; kept **separately from database backups**; never in Git, chat, tickets or logs.
* Install: `SETTINGS_ENCRYPTION_KEY=<key>` in the production `.env` before the first start. Verify without revealing it: `docker compose -f docker-compose.prod.yml exec -T backend python -c "from app.core.config import get_settings as g; print('explicit key active' if g().settings_encryption_key else 'derived key')"` must print `explicit key active`; the same in `worker`.
* Rotation policy (the approved text must be recorded): replacing the key makes secrets written under the old key unreadable; re-enter each institution's SMTP password afterwards. Do not rotate together with `JWT_REFRESH_SECRET`. Never rotate during a deployment.
* Restore dependency: a database restore needs the same key. Keep the key with the `.env` bundle in the backup location of section 6, in a different store from the database dump.

## 6. Backup storage and procedure
Storage requirements: a location outside the production host's own disk, access limited to the named custodians, capacity for at least the number of backups you retain (retention is **[OWNER TO SUPPLY]**), and a separate protected location for the secrets bundle (`.env`, key). The location is **[OWNER TO SUPPLY]**.
Backup before every deployment (the production backend migrates when it starts):
1. `bash infra/ops/backup-restore-rehearsal.sh <output-dir>` on the host: writes `db.dump` (`pg_dump -Fc` as superuser), `files.tar` (the `lms_files` volume), `SHA256SUMS`; verifies the checksums; restores into a scratch database and scratch volume and compares revision, table row counts, policy/trigger/index counts and the file tree; removes only what it created. `REHEARSAL OK` is required.
2. Copy `db.dump`, `files.tar`, `SHA256SUMS` to the backup storage; verify the checksums again there.
3. Back up `.env` and the key separately (section 5). On a brand-new empty host record "nothing to back up" in the deployment log.
Status: the script was rehearsed on the development host (8 Dec 2026). A rehearsal on the production host has not happened.

## 7. Recovery procedure (PostgreSQL and `lms_files`)
Authorised only by the rollback operator. Never use `alembic downgrade` as the rollback.
1. `docker compose -f docker-compose.prod.yml stop caddy backend worker`.
2. Verify the chosen backup: `sha256sum -c SHA256SUMS`.
3. Restore the database first: create an empty database and `pg_restore -U postgres -d <db> --exit-on-error < db.dump` (as the rehearsal script does, using the real name only after the data in it is confirmed disposable or itself backed up). Restore `files.tar` into the `lms_files` volume.
4. Restore `.env` and the key if the host was rebuilt.
5. Start in order: `postgres`, `redis`, `clamav` (wait `healthy`), `backend` (check `alembic current` is the revision stored in `alembic.txt`), `worker`, `caddy`.
6. Verify: section 10 health checks and the scanner self-test; log in as a test user in a throw-away institution.
7. Record the event; the owner decides on any retry. Do not improvise destructive operations (no volume deletion, no `down -v`).

## 8. Startup order and migration approval
Order: `postgres` and `redis` (healthy) -> `clamav` (healthy; up to 5 minutes the first time while definitions download) -> `backend` -> `worker` -> `caddy` and `frontend`. The backend container runs, at every start, `alembic upgrade head` and `python -m app.scripts.sync_system_roles` before the web server.
Migration approval procedure: (1) migration review recorded as approved (readiness 23.3); (2) decision 9 answered, fixing the expected head (0023, or 0024 if approved and committed); (3) verified backup and scratch restore done immediately before; (4) the supervisor confirms the expected head in writing; (5) only then start the backend; (6) check `docker compose -f docker-compose.prod.yml exec -T backend alembic current`. After the first apply: `exec backend python -m app.scripts.register_native_datasets` (dry run; three digests must match), then with `--apply --operator "<name>"`.

## 9. ClamAV scheduling and alerting (decisions 6 and 7)
Run in both services: `docker compose -f docker-compose.prod.yml exec -T <backend|worker> python -m app.scripts.check_scanner_health [--skip-selftest] --max-age-hours <critical>`.
Exit codes: 0 healthy; 1 unreachable; 2 definitions stale or date unreadable; 3 self-test failed; 4 scanner mode is not clamd. Recommended (not approved): availability and freshness every 15 minutes, full self-test hourly, container health every 5 minutes; warning 48 h, critical 72 h; alert after two consecutive failures (exit 3: alert at once).
Scheduler: **[OWNER TO SUPPLY]** (cron, systemd timer or Task Scheduler on the production host). Alert channel and recipient: **[OWNER TO SUPPLY]**. No alerting platform exists in the repository and none was assumed.
Escalation: restart `clamav`, wait `healthy`, rerun both checks; exit 2: check freshclam errors and outbound access, then restart (a restart loads the newest definitions); not recovered in 30 minutes: tell the security owner and freeze dataset approvals; never set `MALWARE_SCANNER=disabled`. While it fails, scans return unavailable and nothing external can be approved or imported (fail closed).
Alert acceptance test: stop `clamav`, confirm the alert reaches the named recipient, start it, confirm recovery.

## 10. Health-check commands (after startup)
* Stack: `docker compose -f docker-compose.prod.yml ps` (all `Up`; postgres, redis, clamav `healthy`).
* Backend: `curl -fsS https://<hostname>/api/v1/health` returns 200. Worker: `docker compose -f docker-compose.prod.yml logs --tail 50 worker` shows ARQ running, no errors.
* PostgreSQL: `docker compose -f docker-compose.prod.yml exec postgres pg_isready`. Redis: `exec redis redis-cli ping` returns `PONG`.
* Migration: `exec backend alembic current` shows the approved head.
* Configuration identity: `exec backend env` and `exec worker env` filtered to `MALWARE|CLASSIFICATION` (and key presence without value) must match.
* ClamAV: the check of section 9 in both services; then the stop/start failure test.
* Native packages: `exec backend python -m app.scripts.register_native_datasets` shows three `ok ... already pinned` lines; `exec backend python -m app.scripts.check_strict_readiness` exits 0 (strict stays OFF).
* Isolation and portals: runbook steps 11 and 12 (two throw-away institutions, no cross-visibility, native import once, staff and student sign-in).
* TLS: certificate issued for the hostname; `curl -I https://<hostname>` shows the security headers.

## 11. Rollback responsibilities
| Responsibility | Owner |
|---|---|
| Decide to stop the rollout | deployment supervisor or rollback operator, either alone |
| Execute recovery (section 7) | rollback operator |
| Confirm recovery verification (sections 7 and 10) | deployment supervisor |
| Decide whether to retry | deployment owner |
| Communicate to institutions | [OWNER TO SUPPLY] |
Rollback inputs that must exist BEFORE starting: verified database dump and files archive with checksums; the previous release revision or image reference (none exists for a first deployment, so recovery is "restore the pre-start state"); the `.env` and key bundle; this document and the runbook accessible offline; the named operator reachable during the window.

## 12. Out of scope, still prohibited
Moodle-derived imports and any real Moodle backup (D6 and rights clearance first); strict-mode activation (separate written approval); new features; changes to Demo University or Savitha content on any environment.
