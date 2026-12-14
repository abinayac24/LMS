# AgnoHire LMS-AH: owner decision package

Prepared 8 December 2026 for the owner. **Nothing in this package is approved.** Every "Recommended answer" is a recommendation. Every record field is blank.
The authoritative register stays `docs/OWNER_DECISIONS.md`; after you answer here, your written answers are copied into that register (or tell Claude "this is my written authorization for item N" and it will record it, quoting your words). Blank, "pending" or an unanswered field means NOT approved.

**How to answer:** for each decision write `APPROVED`, `REJECTED` or `CHANGED TO: ...`, then your name, the date, and where your written authorization is kept (e-mail, ticket, signed page).
**Scope used throughout:** "native-only" = the platform with the three native packages (python-fundamentals, java-basics, c-programming) and no Moodle-derived content.

## Quick view
| # | Decision | Blocks native-only deployment | Blocks Moodle acceptance |
|---|---|---|---|
| 1 | D3 source-file downloads | No | Only for a course containing source files |
| 2 | D4 embedded video | No | Only for a course embedding video |
| 3 | D6 original-backup retention/deletion | No | **Yes** |
| 4 | D8 provenance attribution | No | No |
| 5 | Approved malware scanner list | No (gates external packages) | **Yes** |
| 6 | ClamAV freshness thresholds | **Yes** | Yes |
| 7 | Alert recipient and channel | **Yes** | Yes |
| 8 | CI provider | No | No |
| 9 | Migration 0024 (REVOKE) | No (fixes head at 0023 or 0024) | No |
| 10 | SETTINGS_ENCRYPTION_KEY and rotation policy | **Yes** | Yes |
| 11 | Staging environment | No, if you accept a supervised first start without it | No |
| 12 | Strict-mode activation | No (stays OFF) | No |
| 13 | Production release approval | **Yes** | Yes (Moodle needs its own approval) |
| 14 | Commit and tag authorization | **Yes** | No |

## The decisions
Record block for every item: `Decision: ______  Name: ______  Date: ______  Written reference: ______`

### 1. D3 Downloadable source files
* **Question:** May institutions upload and download `.c .h .py .java` files as downloadable course files (stored and downloaded only, never executed or rendered, always malware-scanned)?
* **Recommended:** Approve download-only for those four types.
* **Approved:** courses with source files import completely; the file allow-list grows by four types. **Rejected:** those files stay unimportable and such courses lose them.
* **Evidence required:** your written decision. Engineering follow-up is a separate small task after approval; nothing is implemented now.

### 2. D4 Embedded video
* **Question:** May courses embed video players from outside providers?
* **Recommended:** No for the first release; consider per-institution opt-in later.
* **Approved:** needs a CSP change and a setting; third-party tracking exposure. **Rejected:** video stays as links; no change.
* **Evidence:** written decision; if approved, the names of the permitted providers.

### 3. D6 Original Moodle backup retention and deletion
* **Question:** Where are original Moodle backups stored, for how long, and who deletes them?
* **Recommended:** Outside the repository and outside `datasets/`; a retention period you choose (a number you must supply); deletion when the licence/permission ends; never committed to Git; one named custodian.
* **Approved:** real Moodle acceptance may start (with the other items of section "Moodle acceptance checklist" below). **Rejected / undecided:** no real backup may be handled by anyone on this project.
* **Evidence:** the storage location type, retention period, deletion trigger and custodian, in writing.

### 4. D8 Provenance attribution
* **Question:** Should dataset provenance and rights be stored in the database and shown to users as attribution?
* **Recommended:** Defer unless attribution is a release promise.
* **Approved:** needs a reviewed migration and importer change (future task). **Rejected/deferred:** provenance stays in the package review records only.
* **Evidence:** written decision; if approved, what must be shown and to whom.

### 5. Approved malware scanner list
* **Question:** Is ClamAV (clamd with freshclam updates) the only approved scanner, and who may approve adding another?
* **Recommended:** ClamAV only; adding one requires your written approval and a code change.
* **Approved:** external packages can be approved after a clean ClamAV scan. **Rejected:** no external package may be approved until you name an alternative.
* **Security note:** "clean" means no known signature, not proof of safety. Scanning always fails closed.
* **Evidence:** written list of approved scanners and the approver of changes.

### 6. ClamAV warning and critical freshness thresholds
* **Question:** How old may the loaded virus definitions be before a warning and before a critical alert?
* **Recommended:** Warning 48 hours, critical 72 hours.
* **Too lax:** new malware goes undetected. **Too strict:** false alarms (weekends). Imports fail closed either way; the check only notifies people.
* **Evidence:** the two numbers, in writing.

### 7. Monitoring alert recipient and channel
* **Question:** Who is notified when the scanner check fails, through which channel, from which scheduler on the production host?
* **Recommended:** one named operations mailbox plus one named on-call person; a scheduled job (cron or Task Scheduler) running `check_scanner_health` as in `docs/PRODUCTION_OPERATIONS_HANDOFF.md` section 9.
* **Without it:** a failed or stale scanner is noticed only when someone tries an import.
* **Evidence:** the recipient and channel (you supply them), and later a received test alert from a forced failure. Claude has not invented any address.

### 8. CI provider
* **Question:** Which provider will host automated checks (none exists today)?
* **Recommended:** the provider your organisation already uses for source hosting.
* **Without a choice:** all checks stay manual and depend on the release engineer; acceptable for a supervised first release.
* **Evidence:** the provider name.

### 9. Migration 0024 (REVOKE UPDATE/DELETE/TRUNCATE on four governance tables from `lms_app`)
* **Question:** Apply migration 0024 in the same window as 0022/0023?
* **Recommended:** Approve (defence in depth; trialled on an isolated database; no workflow change).
* **Declined:** append-only remains enforced by database triggers; nothing breaks. The release head is then 0023 instead of 0024.
* **Evidence:** written decision. If approved, the proposal file `docs/proposals/0024_revoke_dataset_governance_dml.py.proposed` is moved into `backend/alembic/versions/` as part of the authorized commit and the governance tests are rerun.

### 10. SETTINGS_ENCRYPTION_KEY and rotation policy
* **Question:** Approve an explicit Fernet key, generated by you, kept in your secret store and backed up separately from the database, with the rule "rotating the key means re-entering stored SMTP passwords"?
* **Recommended:** Approve; the key is set in the production `.env` before the first start.
* **Approved:** stored credentials are independent of the JWT secret. **Rejected:** a key derived from the JWT refresh secret is used; later rotating that secret would make stored SMTP passwords unreadable.
* **Risk to accept:** losing the key makes those secrets unreadable (visible as a log code, never silent); there is no previous-key list.
* **Evidence:** written decision; later, the verification output `explicit key active` (no key value is ever shown to Claude or in logs).

### 11. Staging environment
* **Question:** May a staging environment exist, and may it hold a restored copy of production data?
* **Recommended:** Yes, a staging host with synthetic data; production data only after a separate written approval naming who may access it.
* **No staging:** the first production start is also the first full-stack start, so it must be supervised with the rollback ready. Record that acceptance if you choose this.
* **Evidence:** written decision.

### 12. Strict-mode activation
* **Question:** Switch `DATASET_CLASSIFICATION_STRICT` on in production?
* **Recommended:** Leave OFF at launch; revisit after the three native packages are pinned in production and the readiness check passes there.
* **ON:** unknown, marker-free packages are blocked until pinned. **OFF:** they import as native.
* **Status:** stays OFF unless you approve in writing.

### 13. Production release approval
* **Question:** Approve deployment of the frozen candidate to production, native-only scope, using the runbook?
* **Recommended:** Conditional approval once every "Yes" in the native-only column above is decided and the gates in `docs/OWNER_DECISIONS.md` section C pass.
* **Approving authorises** only the runbook steps for native-only use. It does not authorise Moodle imports or strict mode.
* **Evidence:** written approval naming the release (commit and tag) and the supervised time window.

### 14. Commit and tag authorization
* **Question:** May Claude create the release commit and tag on the stated branch and scope? Nothing is pushed unless you say so separately.
* **Recommended:** Yes: a new branch `release/native-1.0.0` from `main`, one commit, tag `lms-ah-v1.0.0-native` (names are proposals; you may change them).
* **Why it matters:** the candidate is uncommitted; production must run a named, reproducible revision.
* **Evidence:** the approved branch name, commit scope (section "Release freeze checklist"), tag name, and whether to push.

## Recommended initial release profile (a recommendation, not an approved configuration)
| Area | Recommended initial state |
|---|---|
| Native AgnoHire LMS functionality | enabled |
| Native dataset catalogue (python-fundamentals, java-basics, c-programming) | enabled |
| Institution-level dataset imports | enabled (native packages) |
| Moodle-derived imports | disabled in practice: no external package is registered or approved; none may be imported until D6, rights clearance and real acceptance |
| Strict mode | OFF (`DATASET_CLASSIFICATION_STRICT=false`) |
| ClamAV scanning | mandatory (`MALWARE_SCANNER=clamd`), fail-closed; never `disabled` |
| Tenant isolation and forced row-level security | maintained as built |
| Quarantine and platform-admin authorization | maintained as built |
| `SETTINGS_ENCRYPTION_KEY` | explicit key required before first start (decision 10) |
| Backups | verified database and `lms_files` backups with a scratch restore on the production host before startup |
| Monitoring | scheduled scanner check with a named recipient, tested with a forced failure, before go-live |
Note: no setting exists that technically "turns off" Moodle imports; the control is governance: an external package cannot be imported without a registered external classification, an approved server scan and reviewer approval, and none will exist.

## Release freeze checklist (prepared; NOTHING committed or tagged)
**State at preparation:** branch `main`, HEAD `8fdf311`, 91 changed paths (29 modified tracked, 62 untracked paths; 438 individual files because untracked directories expand, mostly `datasets/`), no stashes.
**Inventory (counts by area):** datasets/courses 195 (c-programming, java-basics, README), datasets/python-fundamentals 115, datasets/tools 32 (converter), backend/app 29, backend/tests 22, frontend/src 15, backend/alembic 6, infra/ops 3, infra/test 2, infra/postgres 1, docs (readiness, owner register and package, runbook, handoff, proposals and earlier architecture notes), compose files 2, env templates 2, `GO_LIVE.md`, `CLAUDE.md`, `.gitattributes`, `infra/caddy/root.crt`. The exact per-file list with SHA-256 is printed by `bash infra/ops/release-manifest.sh` (stored copy: `_ops-backups/20261208-1332-ownergate/manifest-final.txt`).
**Include (proposed):** everything above except the exclusions below.
**Exclude (proposed; owner confirms):**
* `infra/caddy/root.crt`: locally regenerated certificate, not part of this release (keep in the working tree, do not commit).
* `.env` (already Git-ignored), any `*.dump`, `*.tar`, `_backup-rehearsal-*`, `_ops-backups` (outside the repository anyway), `node_modules`, `__pycache__`.
* `backend/alembic/proposed/` duplicates 0020/0021 that are already in `versions/`; confirm whether to include (harmless) or leave out.
* `backend;C` stray empty folder (Git ignores empty folders).
* `CLAUDE.md` (40 added lines): owner confirms inclusion.
* `docs/proposals/0024_...proposed` is included as a document; it becomes a migration only if decision 9 is approved.
**Line endings:** the working tree has no CRLF in any changed text file; `core.autocrlf=true` on this machine; `.gitattributes` forces LF for `*.sh`. After committing, verify with `git ls-files --eol infra/postgres/init/02-role-passwords.sh` (expect `i/lf w/lf`).
**Verifications to repeat immediately before committing:** native hashes `6018675c...`, `7535115b...`, `866bd31d...` (the manifest's "native packages" lines); migration head `0023` (or `0024` if approved) in the repository and `0023` live until deployment; `docker compose -f docker-compose.prod.yml config -q` renders; unit tests; the governance integration set.
**Manifest regeneration:** `bash infra/ops/release-manifest.sh > manifest.txt` before and after the commit; the digest line must match except the git lines.
**Proposed commit message:** `Release candidate: governed dataset import, ClamAV scanning, quarantine and production hardening` followed by a short list of areas; trailer line as required by the session attribution rules.
**Proposed tag convention:** `lms-ah-vMAJOR.MINOR.PATCH-<scope>`, first tag `lms-ah-v1.0.0-native`; branch `release/native-1.0.0`. No force-push, no history rewrite, no push without explicit authorization.
**Wait for:** your written authorization stating branch, commit scope and tag name.

## Moodle acceptance checklist (engineering frozen; no download, no processing)
All must exist before any backup file is copied anywhere:
1. An authorized Moodle course backup (`.mbz`, Moodle 3.x or 4.x) exported by the course owner with **no user data** (users, enrolments, logs excluded).
2. The course owner's written ownership or licensing permission, with the licence and any restrictions.
3. A written confirmation that user and personal data are excluded, supported by the offline inspection in `docs/MOODLE_INTEGRATION_READINESS.md` section 14.
4. **D6 approved** (decision 3): storage location outside the repository and `datasets/`, retention period, deletion trigger, named custodian.
5. **Provenance attribution decision** (D8, decision 4) recorded, even if "deferred".
6. **Approved malware scanner confirmed** (decision 5), thresholds and alerting operational (decisions 6 and 7).
7. Production release approved for native scope (decision 13) and a separate written approval for the Moodle scope.
Then the procedure in readiness section 20.4 applies (offline conversion, human review, real scan, authenticated approval, import into an isolated test institution).
Never download or use a random Moodle backup.

## Final GO / NO-GO table (8 Dec 2026)
| Area | Status | Basis |
|---|---|---|
| Engineering acceptance | **GO** | audits and tests recorded in readiness sections 22 to 25; no open engineering defect |
| Owner approval status | **NO-GO** | 14 of 14 decisions pending; no written authorization |
| Release candidate | **NOT FROZEN** | uncommitted working tree; manifest reproducible; commit/tag not authorized |
| Production host readiness | **NO-GO** | no production host or production `.env` supplied |
| Backup readiness | **PARTIAL** | procedure rehearsed on the development host only; production backup storage and a production-host scratch restore outstanding |
| Monitoring readiness | **NO-GO** | script exists and was exercised; no scheduler, recipient or channel supplied |
| Moodle acceptance | **PENDING** | no authorized backup, D6 undecided |
| Strict-mode status | **OFF** (as required) | activation not requested or approved |
**Overall: NO-GO for production today. Native-only deployment becomes a conditional GO once the owner supplies the items below.**

## What the owner must supply before the next execution task
1. Written answers to decisions 6, 7, 10, 13 and 14 (mandatory), and 9, 11 (and ideally 1 to 5, 8, 12).
2. For 14: branch name, commit scope (confirm the exclusions above), tag name, push yes/no.
3. The production host (access method and who operates it), the real hostnames/DNS and the ACME contact for Caddy.
4. A production `.env` prepared by the owner (strong database role passwords, JWT secrets, SMTP settings, the encryption key), kept out of the repository and out of this conversation; Claude only verifies presence and non-placeholder status.
5. Backup storage location outside the host disk, with who may access it.
6. The scanner alert recipient and channel, and the scheduler to use.
7. Names: the supervisor of the deployment, the rollback operator, and the maintenance window.
