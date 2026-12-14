# AgnoHire LMS-AH: production authorization pack and deployment runbook

Prepared 8 December 2026. Nothing in this document has been executed against production. The owner decides every item in section 2;
nothing here is a decision. Evidence and test history: `docs/MOODLE_INTEGRATION_READINESS.md` sections 19 to 24.

## 1. Release candidate (what is being released)
* The candidate is **the working tree on top of Git HEAD `8fdf311` (branch `main`), about 90 modified or untracked paths, nothing committed.**
  HEAD alone is NOT the release. Before deployment the owner must have the candidate committed (and ideally tagged) so that
  "what runs in production" is a named revision. This task did not commit (forbidden).
* `bash infra/ops/release-manifest.sh` prints the manifest: Git head/branch, every changed or untracked file with its SHA-256, source-tree digests,
  migration head, the three native package digests and registration ids, required/optional production variables, the worker command, image ids, scanner and definition
  version. Run twice on an unchanged tree it gave the identical digest (`80e8ee42...` on 8 Dec 2026 at 13:3x local; saved in `_ops-backups/20261208-1309-prodauth`).
  After the candidate is committed, rerun it and compare: the digest must be the same except for the git lines.
* Migration head in the repository: 0023 (0024 is a proposal only, section 3.3). Native packages (unchanged, matched on 8 Dec):
  `python-fundamentals` 6018675c5bd8db525ff3479df0f788f9b8dfb8ec042ba5e5b26b4f7db56d5cfd,
  `java-basics` 7535115b004f8faad88b4ebd241c6609094b5e73e18a3ec0c9d48d58e9984b03,
  `c-programming` 866bd31d290fa77d2803691dafceb83e56482cc014b2e3f32c9451f4afbe4ef3.
* Registration ids belong to the development database; production gets its own ids when `register_native_datasets --apply` runs. The package digests are what must match.
* Production image ids do not exist yet (production images are built on the host). Record `docker image ls --no-trunc` output in the deployment log.

## 2. Owner decision sheet
Moved: the single approval sheet and the deployment authorization gate are in `docs/OWNER_DECISIONS.md` (13 decisions plus the commit/tag authorization; all PENDING).
Where this runbook says "decided", it means recorded there in writing.

## 3. Findings and procedures closed in this task

### 3.1 Encryption key (SETTINGS_ENCRYPTION_KEY)
What it protects: per-institution SMTP passwords (tenant settings, platform email settings) and queued student credentials (`credential_deliveries.secret_enc`). Cipher: Fernet.
Reviewed behaviour and changes made (small, backend only, covered by tests):
* Gap found: **neither compose file passed `SETTINGS_ENCRYPTION_KEY` into the containers**, so setting it in `.env` had no effect. Both compose files now pass it (empty by default, identical behaviour to before).
  The key is documented in `.env.example`, `.env.production.example`, and here.
* Selection: explicit key if set, else a key derived from `JWT_REFRESH_SECRET` (unchanged).
* **Existing credentials stay decryptable.** When the explicit key is set, decryption also tries the derived key, so anything stored before the key was introduced still reads; it is re-encrypted with the explicit key the next time it is saved. Writes always use the primary key.
* **Invalid key fails at start-up** (not at first request) with a message that never contains the value; pydantic input echo is disabled (`hide_input_in_errors`), so a bad setting can no longer print the other secrets either.
* **Unreadable secrets are observable:** a warning log `SETTINGS_SECRET_UNDECRYPTABLE` (no token, no key), the value is treated as "password unset" (never plaintext, never a crash); queued credentials end `failed / SECRET_UNAVAILABLE` (already so).
* **Rotation:** rotating the explicit key A to B makes secrets written under A unreadable (there is no previous-key list); the warning above then appears and the institution's SMTP password must be re-entered in Settings. This is stated, not silent. Supporting a previous-key list would be a feature and needs your approval.
  Rotating `JWT_REFRESH_SECRET` also logs out all sessions; do not combine the two.
* Live check (8 Dec, read-only): the development database holds no stored SMTP password and no queued credential secret (counts 0), so no live data depended on the key.
Procedure (owner performs it; Claude generated nothing and rotated nothing):
1. On a trusted machine: `python -c "from cryptography.fernet import Fernet;print(Fernet.generate_key().decode())"`. Store it in your secret store with the other production secrets.
2. Put it in the production `.env` as `SETTINGS_ENCRYPTION_KEY=...` before the first start. Never commit `.env`; never paste the key into tickets or chat.
3. After start: `docker compose -f docker-compose.prod.yml exec -T backend python -c "from app.core.config import get_settings as g; print('explicit key active' if g().settings_encryption_key else 'derived key')"` must print `explicit key active`.
4. Include the key in the backup of secrets (section 5, step 4); a database restore without it leaves SMTP passwords unreadable.
5. Test: save an institution SMTP password in a throw-away institution, restart the backend, send a test email.

### 3.2 Production database role passwords (new finding, fixed)
`infra/postgres/init/01-roles.sql` creates `lms_owner` and `lms_app` with **development passwords**. `.env.production.example` lists `LMS_OWNER_PASSWORD` and `LMS_APP_PASSWORD`, but nothing consumed them, so a fresh production database would have either refused the "strong" passwords in `DATABASE_URL`, or run on the known development passwords.
Fix: `infra/postgres/init/02-role-passwords.sh` sets the real passwords on first initialisation; `docker-compose.prod.yml` passes both variables (required) to the postgres container. The development compose is unaffected (no-op). Tested on a throw-away postgres container: with the variables set the new passwords (containing quote characters) log in over the network and the development passwords are refused.
Limits: it only runs on an EMPTY data directory. If a production volume already exists, set them manually: `ALTER ROLE lms_app PASSWORD '...'` as postgres, and keep `DATABASE_URL`/`MIGRATION_DATABASE_URL` in step. The passwords must not contain characters that break the URL (use URL-safe characters or percent-encode in the URLs).

### 3.3 Permission discrepancy on the four governance tables
* Facts (live dev database, 8 Dec): `lms_app` holds `INSERT, SELECT, UPDATE, DELETE` on `dataset_source_registrations`, `dataset_review_decisions`, `dataset_scan_records`, `dataset_quarantines` (ACL `arwd`), although 0022/0023 grant only SELECT and INSERT. Cause: `ALTER DEFAULT PRIVILEGES ... GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO lms_app` in `01-roles.sql`. Not exploitable: row triggers refuse UPDATE and DELETE for every role, TRUNCATE triggers exist, and the TRUNCATE privilege is not granted. Production uses the same init script (mounted by `docker-compose.prod.yml`), so it is expected to be identical; this must be confirmed on the production database (`\dp dataset_*`).
* Application code never updates or deletes these tables (searched); only tests that expect refusal do.
* Recommendation: apply the corrective migration, but it is not necessary for correctness and is **not applied**. Proposed file: `docs/proposals/0024_revoke_dataset_governance_dml.py.proposed` (REVOKE UPDATE, DELETE, TRUNCATE; downgrade re-grants).
* Safety trial (8 Dec, isolated `lms_test` only, nothing live): migration 0024 applied by Alembic; privileges afterwards `lms_app=ar` on all four; governance/authority/quarantine integration tests: 18 passed (2 worker tests skipped by design without the harness). To adopt it: copy the file into `backend/alembic/versions/` without the suffix, rerun the suites, and execute it in the same maintenance window as 0022/0023 (a few milliseconds, no locks of note).

### 3.4 ClamAV monitoring specification
Tool: `python -m app.scripts.check_scanner_health [--max-age-hours N] [--skip-selftest]`, run in BOTH services (each reads its own settings). Exit codes: 0 healthy; 1 daemon unreachable or not ClamAV; 2 loaded definitions older than the threshold or date unreadable; 3 self-test failed; 4 scanner mode not `clamd`.
| Check | Command (production) | Frequency | Alert |
|---|---|---|---|
| Availability and freshness | `docker compose -f docker-compose.prod.yml exec -T backend python -m app.scripts.check_scanner_health --skip-selftest --max-age-hours 72` and the same with `worker` | every 15 min | exit non-zero on two consecutive runs |
| Full self-test | same without `--skip-selftest` | hourly | exit 3 once: page the operator (a wrong answer is serious) |
| Container health | `docker compose -f docker-compose.prod.yml ps clamav` shows `healthy` | every 5 min | not healthy for 10 min |
Freshness threshold: recommended 48 h warning, 72 h critical (ClamAV publishes daily; freshclam checks 12 times a day). The owner chooses the numbers (sheet row "Freshness").
Fail-closed is unchanged: while any condition holds, scans return unavailable/failed and no external package can be approved or imported; the check only tells people.
Escalation: (1) exit 1 or 3: `docker compose ... restart clamav`, wait `healthy` (up to 5 minutes), rerun both checks; (2) exit 2: check `docker compose logs clamav` for freshclam errors and outbound HTTPS to the ClamAV mirrors, restart (a restart loads the newest database), rerun; (3) not recovered in 30 minutes: tell the security owner and leave dataset approvals frozen; do NOT set `MALWARE_SCANNER=disabled`.
Recovery verification: both services print `SCANNER HEALTHY`, loaded definition date is within the threshold, and the self-test shows clean=clean, EICAR=infected.
**External dependency (no scheduler or alert channel exists in the repository or was assumed):** minimum setup is one scheduled job on the production host (cron, a systemd timer or the Windows Task Scheduler) that runs the commands above and sends an email or message on non-zero exit to a named mailbox or on-call person. Example cron line (host's local mail or a mail relay must exist): `*/15 * * * * cd /opt/lms && docker compose -f docker-compose.prod.yml exec -T worker python -m app.scripts.check_scanner_health --skip-selftest || echo "scanner check failed" | mail -s "AgnoHire scanner alert" ops@example.invalid`.

### 3.5 Real Moodle acceptance: pending
No `.mbz` exists in the workspace; nothing was downloaded or processed; no compatibility is claimed. To start, the owner supplies ALL of: (1) a Moodle 3.x/4.x course backup exported with no user data; (2) the course owner's written permission and licence; (3) a no-personal-data statement plus the offline inspection in readiness section 14; (4) D6 decided; (5) a named custodian and a storage path outside the repository and `datasets/`. Procedure afterwards: readiness section 20.4.

## 4. Production host checklist (verify on the host before anything is started)
| Item | Requirement | Verify |
|---|---|---|
| OS, CPU, RAM | 64-bit Linux; at least 4 GB RAM free for the stack plus 3 GB reserved by `clamav` (`mem_limit: 3g`, 300 s start period) | `free -m`, `docker stats` after start |
| Docker | Docker Engine and Compose v2 (this machine: Docker 29.9.3, Compose 5.7.0 were used for all evidence) | `docker --version; docker compose version` |
| PostgreSQL | `postgres:16-alpine` in compose, no published port, volume `pgdata`; first start runs `01-roles.sql` and `02-role-passwords.sh` (3.2) | after first start: `docker compose ... exec postgres pg_isready` |
| Redis | in compose, no published port | `exec redis redis-cli ping` |
| Persistent storage | volume `lms_files` (uploads) and `pgdata`, `clamav_db`, `caddy_data` on a disk with room for growth and for the backups of step 4; disk size is the operator's call | `df -h` on the Docker data directory |
| Backend and worker | one image, two services; same environment block (shared `backend-env`), so scanner and governance settings cannot differ | step 9 |
| Caddy and TLS | ports 80/443 (+443/udp) reachable from the internet; DNS for `lms.agnocon.com` pointing at the host; `ACME_EMAIL` set; `Caddyfile.prod` serves only that hostname, so any other institution hostname needs its own DNS and Caddy entry (confirm the intended tenant hostnames) | certificate issued, `curl -I https://lms.agnocon.com` |
| ClamAV | outbound HTTPS to the ClamAV mirrors (definition updates); no published port | `check_scanner_health` |
| Secrets | `.env` complete: POSTGRES/LMS_OWNER/LMS_APP passwords, `JWT_ACCESS_SECRET`, `JWT_REFRESH_SECRET`, `SETTINGS_ENCRYPTION_KEY`, SMTP, `ACME_EMAIL`; `DATASET_CLASSIFICATION_STRICT=false` | `docker compose -f docker-compose.prod.yml config -q` (renders only; does not start) |
| Backup storage | a location outside the Docker host's own disk for the dump, the files archive and the secrets bundle | write and read a test file |
| Monitoring and logging | scheduler and alert channel of 3.4; container logs retained (`docker compose logs`, JSON logs; secrets are redacted by the logging layer) | one forced failure produces one alert |
| Restore host | somewhere to run a scratch restore (can be the same host with a different database name) | step 5 |

## 5. Ordered deployment runbook (do not execute without the owner's explicit authorisation)
Each step: **P** prerequisites, **X** execution, **E** expected result, **F** failure response. Stop at the first failure; nothing later runs until it is resolved.
1. **Owner approval verification.** P: section 2 filled in. X: the release engineer checks that every "Blocks: Yes" row has a decision and date, and the candidate is committed or tagged. E: all present; "Release" approved in writing. F: do not proceed.
2. **Production host verification.** P: section 4. X: walk the table. E: every row verified. F: fix before continuing; record deviations.
3. **Encryption-key and secrets verification.** P: 3.1 steps 1-2. X: `docker compose -f docker-compose.prod.yml config -q`; confirm `.env` is not in Git and holds all required variables; no placeholder values. E: renders with no error. F: correct `.env`.
4. **Verified backup (first deployment: also of any pre-existing production volumes).** P: step 2. X: `bash infra/ops/backup-restore-rehearsal.sh <dir>` pattern run on the host (database dump with `pg_dump -Fc -U postgres`, tar of `lms_files`, SHA-256 file) plus a copy of `.env`/key material stored separately. On a brand-new empty host there is nothing to back up; record that. E: `SHA256SUMS` verifies. F: do not migrate.
5. **Scratch-restore confirmation.** P: step 4. X: the same script restores into a scratch database and volume and compares. E: `REHEARSAL OK`. F: investigate; no deployment without a working restore.
6. **Migration review and approval.** P: readiness 23.3, section 3.3. X: confirm head is 0023 (or 0024 if approved) and that the backup in 4 is the one taken immediately before. E: signed-off review. F: do not start the backend.
7. **Release-candidate manifest verification.** P: candidate committed. X: `bash infra/ops/release-manifest.sh` on the build host and compare with the stored manifest. E: identical digest (git lines aside). F: the tree differs from what was approved: stop and reconcile.
8. **Supervised first deployment.** P: steps 1-7; a named observer. X: `docker compose -f docker-compose.prod.yml build`, then `up -d postgres redis clamav`, wait `healthy`, then `up -d backend worker`, then `up -d caddy frontend`. The backend runs `alembic upgrade head` at start. Then `exec backend python -m app.scripts.register_native_datasets` (dry run, matches the three digests), then with `--apply --operator "<name>"`. E: containers up, `alembic current` = head, three registrations. F: read `docker compose logs backend`; on migration failure restore the step-4 backup; never `alembic downgrade`.
9. **Backend and worker health.** X: `curl https://<host>/api/v1/health` = 200; `exec backend env | grep -E "MALWARE|CLASSIFICATION|SETTINGS_ENCRYPTION"` shows key present (do not print values) and the same in `worker`; worker log shows ARQ started and no errors. E: identical governance environment. F: fix the environment mismatch; restart both.
10. **ClamAV self-test.** X: `check_scanner_health` in both services; then `stop clamav`, confirm both exit 1; `start clamav`, wait healthy, confirm exit 0. E: as stated. F: 3.4 escalation.
11. **Tenant isolation verification.** X: create two throw-away institutions (platform console), a user in each; confirm each sees only its own courses and cannot open the other's course URL (404/403); delete or archive them afterwards through the console. E: no cross-visibility. F: stop, treat as a security incident, restore from backup.
12. **Native dataset import verification.** X: in a throw-away institution, import `python-fundamentals` through Dataset Setup; confirm completion, lesson content, no duplicate on a second run. E: imported once. F: check worker log and governance status codes (`GOVERNANCE_*`).
13. **Monitoring and alert verification.** X: install the scheduled checks of 3.4; force one failure (stop clamav) and confirm the alert reaches the named person; restore. E: alert received, then recovery. F: the go-live stays "supervised" until alerting works.
14. **Rollback and recovery.** Trigger: any failure in steps 8-12 that cannot be fixed forward. X: `docker compose -f docker-compose.prod.yml stop backend worker caddy`; restore the verified database dump and `lms_files` archive (database first, then files); redeploy the previous image tag if one exists; start postgres, redis, clamav, backend (confirm `alembic current` is the OLD revision), worker, caddy; rerun steps 9-10. E: the previous state is back. F: escalate to the owner; do not improvise on production data. The restore order is documented in `infra/ops/README.md`; a restore over a production database has not been rehearsed (only a scratch restore).
