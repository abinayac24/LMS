# Moodle final remediation plan

Date: 12 December 2026 · Current classification: **B. PRODUCTION DEPLOYED — UPLOADS DISABLED** (unchanged; nothing here upgrades it).
This round changed no production configuration, data or migration. The only code change is in the throwaway test rig (section 2).

## 1. Blocker triage (from `docs/MOODLE_FINAL_COMPLETION_AUDIT.md`)

| # | Blocker | Owner | Status |
|---|---|---|---|
| 1 | "0024 absent" rig test failed | Engineering | **COMPLETED** (repaired, 6/6, section 2) |
| 2 | D6 retention, access, deletion decision and reference | Project owner | AWAITING AUTHORIZATION |
| 3 | Written rights for the specific backup | Project owner / rights holder | AWAITING AUTHORIZATION |
| 4 | Private encrypted S3 bucket, credentials | Infrastructure owner | BLOCKED (external) |
| 5 | Real-server S3 test | Engineering, after 4 | BLOCKED by 4 |
| 6 | Live Platform Admin walkthrough | Project owner (credential or personal sign-in) | AWAITING ACCESS |
| 7 | Restart policy for postgres/redis/mailpit | Engineering, deployment change | PREPARED, awaiting go-ahead (section 6) |
| 8 | Real backup procedure, UAT scenarios, checklists | Engineering | **COMPLETED** (sections 4, 5, 7, 8) |
| 9 | Real backup import and UAT execution | Engineering with owner | BLOCKED by 2, 3, 4, 6 |
| 10 | Strict classification mode | Project owner | AWAITING DECISION |

## 2. The "0024 absent" test: repaired, not retired
**Root cause (verified):** the rig reset script (`e2e/reset-moodle-rig.sh`) built the "like live before 0024" state by running `alembic upgrade head` and simply not running a separate apply step. When 0024 moved into `backend/alembic/versions/` for the live deployment, `upgrade head` applied it by itself, so the rig database was at 0024 and the UI correctly showed "Uploads closed" instead of "Not activated for this environment". The product behaved correctly; the harness assumption was obsolete (the 30 s timeout was the assertion waiting for text that could no longer appear).
**Decision:** keep the test. It guards a real behaviour: the UI degrades gracefully (503 → "not activated", no upload control) if the table is missing, e.g. after a restore of an older dump.
**Fix:** with `RIG_SKIP_0024=1` the script now runs `alembic downgrade 0023` on the throwaway `lms_browser` database (the script and seeds refuse any other database). **Result (new, 12 Dec):** `moodle-section` in the pre-0024 scenario: 6 passed, 0 failed, 0 skipped (evidence `e2e/evidence-closure-section-live2/`). With the earlier run this makes the rig set 45 passed / 0 failed / 0 not run, counting the pre-repair failure separately in the audit.

## 3. Live verification checklist (Platform Admin and Institution Admin)
Run by an authorized person on the live host. Read-only; do not create submissions.
Institution Admin (tenant account of the institution under test):
- [ ] Sign in; dashboard loads.
- [ ] Sidebar Institution → Administration → Dataset setup opens.
- [ ] Moodle section is above the native catalogue; status "Uploads closed"; D6 note present; no file input.
- [ ] Submission history empty; native catalogue cards load; reload keeps the page.
- [ ] 390 px width: no horizontal scroll.
- [ ] Browser console free of errors.
Platform Admin (existing platform account only):
- [ ] `/platform/login` sign-in succeeds.
- [ ] Sidebar Platform → Moodle review opens; empty state "No submissions".
- [ ] Quarantine and Platform audit open.
- [ ] Signed in as an Institution Admin, `/platform/moodle-review` shows the platform sign-in page and the API returns 401.
- [ ] Capture screenshots to `e2e/evidence-live-platform/` (new folder).

## 4. Private encrypted S3: configuration and deployment (no credentials exist; none are invented)
Settings already in `docker-compose.prod.yml` (all default empty; secrets only via the host secret store or `.env`, never source): `STORAGE_BACKEND=s3`, `STORAGE_S3_ENDPOINT`, `STORAGE_S3_BUCKET`, `STORAGE_S3_REGION`, `STORAGE_S3_ACCESS_KEY`, `STORAGE_S3_SECRET_KEY`, `STORAGE_S3_PATH_STYLE`, `STORAGE_S3_SSE`.
Infrastructure checklist (owner: infrastructure):
- [ ] Dedicated bucket, block all public access (account and bucket level), no public ACL/policy.
- [ ] Server-side encryption enforced (SSE-S3 or SSE-KMS); bucket policy denies unencrypted puts and non-TLS access.
- [ ] Versioning on; lifecycle rules set ONLY after D6 states the retention period (do not set expiry before).
- [ ] Least-privilege key limited to this bucket (Get/Put/Delete/List on the bucket prefix); no admin rights.
- [ ] Credentials stored in the secret manager; rotation owner named.
- [ ] Access logging enabled; bucket in the same jurisdiction as the institutions' data requirements.
- [ ] Separate prefix for quarantined originals (`tenants/<id>/moodle/original/`), already tenant-scoped by `tenant_key()`.
Deployment steps (engineering, after the above and approval): set the variables in the host environment; `docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --no-deps backend worker`; run the storage test suite with a real endpoint (create/read/range/delete/overwrite, SHA-256 round trip, wrong-key 403, no public GET without signature); confirm the object is stored encrypted (`HEAD` shows the SSE header). Uploads stay disabled throughout.
Note: the earlier "S3_BUCKET empty" check used the wrong name; the real variable is `STORAGE_S3_BUCKET` (empty) and `STORAGE_BACKEND` defaults to `local` in prod compose.

## 5. Upload security, archive validation, retention and deletion: review findings
Reviewed in `backend/app/modules/lms/services/moodle_submissions.py` and the converter:
- Upload size capped (`MOODLE_UPLOAD_MAX_MB`, streamed with `max_bytes`); duplicate SHA-256 refused and the duplicate object deleted; wrong type refused before and after upload.
- Archive validation uses the converter's hardened extractor (no links, path traversal, decompression bombs, size limits), then a server clamd scan (fail closed), then the package validator; scan runs again at import.
- Attempt limits: 5 pipeline attempts, 5 import attempts; status machine with row lock.
- **Retention/deletion:** the code deliberately never deletes or expires original backups (`quarantined_pending_d6`); storage deletes happen only for failed/duplicate uploads. This is correct until D6 is decided. **Gap, not a defect:** once D6 is approved, a deletion/expiry job, a reviewer-visible "delete original" action, and an audit row for each deletion must be built (engineering, after D6). No other genuine defect was found; no code change was made.

## 6. Restart policy (analysis only; live configuration not changed)
`docker-compose.yml` (development file, used by the live stack on this host) has `restart: unless-stopped` for caddy, clamav, backend, worker, frontend and student-portal but **none** for postgres, redis and mailpit (the host restarted twice and left them down). `docker-compose.prod.yml` already sets `restart: always` on caddy, postgres and redis; mailpit is not in the prod file (use the real SMTP there).
Proposed change, to apply only with approval during a maintenance window: add `restart: unless-stopped` to `postgres`, `redis`, `mailpit` in `docker-compose.yml`, then `docker compose up -d --no-deps postgres redis mailpit` (a restart of Postgres interrupts the app for seconds; volumes untouched). Alternative without editing files: `docker update --restart unless-stopped agnohire-lms-postgres-1 agnohire-lms-redis-1 agnohire-lms-mailpit-1`.

## 7. Real Moodle backup test procedure (only after owner decisions 1–3 in section 9)
Preconditions: D6 reference recorded; written rights on file; bucket live and tested; verified DB backup taken the same day; reviewer account designated; a throwaway/test institution (not a customer tenant) agreed with the owner.
1. **Prepare:** record backup name, SHA-256, size, source system, rights holder, licence/grant reference in the UAT log. Confirm the `.mbz` is a user-data-free export.
2. **Enable (owner approved):** set `MOODLE_UPLOAD_MODE=enabled` and `MOODLE_D6_APPROVAL_REFERENCE`; recreate backend and worker only. Confirm health and scanner self-test.
3. **Upload** as the test institution's Institution Admin. Expect: scanned, converted, validated, status "awaiting platform review". Record counts of modules/lessons/unsupported activities.
4. **Review** as the platform reviewer: run the server scan; confirm clean; fill in the rights claim and confirmations; approve. Also exercise reject and revoke on a second copy or after approval (revoke then re-approve).
5. **Import** as the Institution Admin: draft course created; verify structure against the source, hidden lessons, no automatic publish; a student account sees nothing until staff publish.
6. **Isolation:** a second institution sees no submission and cannot import it; audit rows exist for upload, scan, approval, import (tenant and platform audit).
7. **Recovery:** kill the worker mid-conversion and mid-import and confirm retry completes without a duplicate course; confirm duplicate upload refused; confirm rollback (see step 8).
8. **Rollback/cleanup:** disable uploads again (`MOODLE_UPLOAD_MODE=disabled`, recreate backend/worker); archive or delete the draft course through the normal course tools (approved by the owner); quarantine path for a revoked approval (`/platform/quarantine`); restore from the same-day DB dump only if data integrity is in doubt.
9. **Sign-off:** attach screenshots and logs; owner signs the UAT record.

## 8. Formal UAT scenarios and acceptance criteria
| ID | Scenario | Acceptance criterion |
|---|---|---|
| U1 | Closed gate | Without D6 reference no upload control, API refuses |
| U2 | Valid backup upload | Reaches "awaiting platform review", counts match the source |
| U3 | Invalid / oversized / wrong-type / corrupt archive | Refused with a clear message, nothing stored |
| U4 | Infected file (EICAR inside a test backup) | Scan "infected", approval impossible |
| U5 | Duplicate upload | Refused, no second record |
| U6 | Platform approve | Only with clean scan, rights claim, confirmations; decision recorded with reviewer and digest |
| U7 | Platform reject and revoke | Import blocked; history keeps every step; affected copies listed |
| U8 | Institution import | Draft course only, hidden lessons, nothing published |
| U9 | Student visibility | Student sees nothing before staff publish; sees published lessons after |
| U10 | Tenant isolation | Other institution cannot list, read or import; platform tokens required for review |
| U11 | Authorization | Institution token refused on platform routes (401/403) |
| U12 | Recovery | Worker restart mid-job completes without duplicates |
| U13 | Audit | Each step has a tenant or platform audit row without secrets |
| U14 | Native regression | Native dataset catalogue, selection, preview, import, retry unchanged |
| U15 | Rollback | Disabling uploads blocks new submissions; existing data intact |
Overall acceptance: every scenario PASS with evidence, no open severity-1/2 defect, owner sign-off. Until executed, all scenarios are NOT RUN.

## 9. Owner decisions and approvals required (exact)
1. **D6:** retention period of original backups, who may read them, deletion rules, backup of originals; written reference to set as `MOODLE_D6_APPROVAL_REFERENCE`. (Form: `docs/MOODLE_D6_APPROVAL_FORM.md`.)
2. **Backup rights:** written permission from the rights holder for each real `.mbz`, naming licence or grant.
3. **Storage:** approve use of the chosen bucket, region and key custody.
4. **Reviewers:** name the platform reviewer(s) (no accounts are created by engineering).
5. **Live Platform Admin check:** provide a credential securely or sign in personally.
6. **Test institution:** designate the tenant for the first real import.
7. **Restart policy change and maintenance window** (section 6).
8. **Enabling uploads** (`MOODLE_UPLOAD_MODE=enabled`) at the start of UAT and disabling at its end.
9. **Strict classification mode** (decision after `python -m app.scripts.check_strict_readiness`).
10. **UAT sign-off** and acceptance of the final classification.

## 10. Task completion summary
Completed: 1, 2 (triage), 3 (test repaired), 4 (checklist), 5 (S3 documentation), 6 (review), 7 (procedure), 8 (UAT), 9 (analysis), 10 (audit update).
Blocked / awaiting authorization: D6, rights, bucket and credentials, real-server S3 test, live Platform Admin check, restart-policy change, real import and UAT, strict mode.
