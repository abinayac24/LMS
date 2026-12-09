# AgnoHire LMS-AH: consolidated owner decision summary (all 14 decisions)

Prepared 9 December 2026. **Nothing here is approved.** Every "Recommended" entry is a recommendation by the engineering side; every status is **PENDING** and every record field is blank, because no written authorization from the owner has been received. This summary adds the consequences and the three "what does it block" columns; the register that counts is `docs/OWNER_DECISIONS.md`, the longer answer form is `docs/OWNER_DECISION_PACKAGE.md`, and the formal checklist for receiving a real Moodle backup is `docs/MOODLE_REAL_BACKUP_ACCEPTANCE_CHECKLIST.md`.

**Scope words.** *Synthetic testing* = the invented Moodle fixtures used so far (nothing here blocks it; it is complete). *Real Moodle acceptance* = importing one authorized, user-data-free backup into an isolated test institution. *Production availability* = running the platform for real institutions (native-only means the three native packages, no Moodle-derived content).

**How to answer:** write `APPROVED`, `REJECTED` or `CHANGED TO: ...`, your name, the date and where the written authorization is kept, in the register. Silence, "pending" or a verbal remark is NOT approval.

## Quick view
| # | ID | Decision | Blocks synthetic testing | Blocks real Moodle acceptance | Blocks production availability (native-only) | Status |
|---|---|---|---|---|---|---|
| 1 | D3 | Source-file downloads (`.c .h .py .java`) | No | Only if the real course contains such files | No | PENDING |
| 2 | D4 | Embedded third-party video | No | Only if the real course embeds video | No | PENDING |
| 3 | D6 | Original backup storage, retention, deletion | No | **Yes** | No (needed before any Moodle content in production) | PENDING |
| 4 | D8 | Provenance attribution to users | No | A recorded answer is needed (deferral is acceptable) | No | PENDING |
| 5 | - | Approved malware scanner list | No | **Yes** | No (gates external packages only) | PENDING |
| 6 | - | ClamAV freshness thresholds | No | **Yes** | **Yes** | PENDING |
| 7 | - | Alert recipient and channel | No | **Yes** | **Yes** | PENDING |
| 8 | - | CI provider | No | No | No (accepted risk for a supervised release) | PENDING |
| 9 | - | Migration 0024 (revoke DML on governance tables) | No | No | No (decides head 0023 or 0024) | PENDING |
| 10 | - | `SETTINGS_ENCRYPTION_KEY` and rotation rule | No | Yes (production-class host) | **Yes** | PENDING |
| 11 | - | Staging environment | No | No (an isolated test institution is enough) | No, if a supervised first start is accepted | PENDING |
| 12 | - | Strict-mode activation | No | No | No (stays OFF) | PENDING |
| 13 | - | Production release approval (native-only) | No | Yes (Moodle needs its own separate approval) | **Yes** | PENDING |
| 14 | - | Commit and tag authorization | No | No | **Yes** | PENDING |

## The decisions
Record for every item: `Decision: ______  Name: ______  Date: ______  Written reference: ______`

### 1. D3: downloadable source files
* **What it means:** whether institutions may upload and students download `.c .h .py .java` files as course files (stored and downloaded only; never executed or rendered; always malware-scanned).
* **Why it matters:** programming courses (including converted Moodle courses) contain such files; today they are refused, so those courses import incompletely.
* **Recommended:** approve download-only for those four types.
* **If approved:** the file allow-list grows by four types after a small follow-up engineering task; affected courses import completely. **If rejected:** those files stay unimportable and the converter keeps reporting them as lost.
* **Blocks:** synthetic testing no; real Moodle acceptance only for a course that has such files; production no.

### 2. D4: embedded video from outside providers
* **What it means:** whether a course page may load a video player from a third-party provider.
* **Why it matters:** an embed loads third-party content (tracking, a looser content-security policy). Off keeps video as plain links.
* **Recommended:** no for the first release; consider a per-institution opt-in later.
* **If approved:** needs a security-policy change, a setting and a named provider list. **If rejected:** video stays as links; nothing changes.
* **Blocks:** synthetic no; real acceptance only for a course that embeds video; production no.

### 3. D6: original Moodle backup storage, retention, deletion
* **What it means:** where the original `.mbz` is kept, for how long, what triggers deletion and who is the custodian.
* **Why it matters:** an original backup may contain personal data and licensed material. No technical control exists yet (`*.mbz` is only Git-ignored); the policy is the control.
* **Recommended:** outside the repository and `datasets/`; a retention period that you choose (a number you must supply); deletion when the permission or licence ends; never committed; one named custodian.
* **If approved:** real Moodle acceptance may start (with the other prerequisites). **If rejected or undecided:** nobody on this project may handle a real backup.
* **Blocks:** synthetic no; **real acceptance yes**; production: not for native-only, but required before any Moodle content.

### 4. D8: provenance and rights shown to users
* **What it means:** whether provenance and rights are stored in the database and shown as attribution to users.
* **Why it matters:** attribution may be a licence condition of a real course; today provenance lives only in the package review record.
* **Recommended:** defer unless attribution is a release promise (a recorded "deferred" is a valid answer).
* **If approved:** a reviewed migration and importer change (a future task). **If deferred:** unchanged.
* **Blocks:** synthetic no; real acceptance needs the answer recorded (deferral is fine); production no.

### 5. Approved malware scanner list
* **What it means:** which scanner(s) may produce the scan that allows an external package to be approved, and who may add another.
* **Why it matters:** only a clean scan from an approved scanner can lead to approval; "clean" means no known signature, not proof of safety. Scanning fails closed.
* **Recommended:** ClamAV only (clamd, signatures kept fresh); adding another needs your written approval and a code change.
* **If approved:** external packages can be approved after a clean ClamAV scan. **If rejected:** no external package may be approved until you name an alternative.
* **Blocks:** synthetic no (the live ClamAV container is already used in tests); **real acceptance yes**; production no (native packages do not need it).

### 6. ClamAV freshness thresholds
* **What it means:** how old the loaded virus definitions may be before a warning and before a critical alert.
* **Why it matters:** too lax and new malware goes undetected; too strict and weekends raise false alarms. Imports fail closed either way; the check only notifies people.
* **Recommended:** warning 48 hours, critical 72 hours.
* **If approved:** the two numbers are configured in the monitoring job. **If rejected/changed:** the numbers you choose are used.
* **Blocks:** synthetic no; **real acceptance yes**; **production yes** (your own deployment gate).

### 7. Alert recipient and channel
* **What it means:** who is told, by what mechanism and from which scheduler, when the scanner check fails or goes stale.
* **Why it matters:** without it a failed scanner is noticed only when someone tries an import.
* **Recommended:** one named operations mailbox plus one named on-call person; a scheduled job (cron or Task Scheduler) running `check_scanner_health` as in `docs/PRODUCTION_OPERATIONS_HANDOFF.md`.
* **If approved:** the recipient is configured and a forced failure must produce one received alert. **If rejected:** monitoring stays manual; not acceptable for a first Moodle import.
* **Blocks:** synthetic no; **real acceptance yes**; **production yes**. No address has been invented.

### 8. CI provider
* **What it means:** which service will run the automated checks (none exists).
* **Why it matters:** without it every check depends on a person remembering to run it.
* **Recommended:** the provider your organisation already uses for source hosting.
* **If approved:** a pipeline can be written (a later task). **If rejected/undecided:** checks stay manual; acceptable for a supervised release.
* **Blocks:** nothing.

### 9. Migration 0024 (revoke UPDATE/DELETE/TRUNCATE on the four governance tables from `lms_app`)
* **What it means:** an extra database privilege restriction on top of the triggers that already make the governance tables append-only.
* **Why it matters:** defence in depth; nothing breaks without it.
* **Recommended:** approve, applied in the same window as 0022 and 0023.
* **If approved:** the proposal file becomes a migration and the governance tests are rerun; release head is 0024. **If declined:** head stays 0023, triggers still enforce append-only.
* **Blocks:** nothing. (No migration has been or will be applied by this task.)

### 10. `SETTINGS_ENCRYPTION_KEY` and rotation rule
* **What it means:** an explicit key, generated and held by you, protecting stored SMTP passwords, backed up separately from the database; rotating means re-entering those passwords.
* **Why it matters:** without it the key is derived from the JWT refresh secret and rotating that secret would make stored SMTP passwords unreadable.
* **Recommended:** approve; set in the production `.env` before the first start (Claude never sees the value).
* **If approved:** stored credentials are independent of JWT secrets; losing the key makes them unreadable (visible as a log code). **If rejected:** the derived-key behaviour remains with that risk.
* **Blocks:** synthetic no; real acceptance on a production-class host yes; **production yes**.

### 11. Staging environment
* **What it means:** whether a second environment may exist and whether it may hold a copy of production data.
* **Why it matters:** with no staging, the first production start is also the first full-stack start.
* **Recommended:** yes, a staging host with synthetic data; production data only after a separate written approval naming who may access it.
* **If approved:** real Moodle acceptance can be rehearsed there. **If no staging:** the first production start must be supervised with rollback ready (record that acceptance).
* **Blocks:** nothing, if the supervised-start risk is accepted in writing.

### 12. Strict-mode activation (`DATASET_CLASSIFICATION_STRICT`)
* **What it means:** whether packages with no source marker are blocked until pinned.
* **Why it matters:** ON is safer but blocks unknown unmarked packages; OFF lets them import as native.
* **Recommended:** leave OFF at launch; revisit after the native packages are pinned in production and the readiness check passes there.
* **If approved (ON):** unknown marker-free packages are blocked until pinned. **If rejected/undecided:** stays OFF (the current state, and the required state until you approve).
* **Blocks:** nothing.

### 13. Production release approval (native-only)
* **What it means:** permission to deploy the frozen candidate to production using the runbook.
* **Why it matters:** it is the single gate before any production change.
* **Recommended:** conditional approval once every "Yes" in the production column is decided and the section C gates of `docs/OWNER_DECISIONS.md` pass.
* **If approved:** only the runbook steps for native-only use are authorized; it authorizes neither Moodle imports nor strict mode. **If rejected:** nothing is deployed.
* **Blocks:** production yes; real Moodle acceptance also needs its own separate written approval.

### 14. Commit and tag authorization
* **What it means:** permission to create a release commit and tag from the uncommitted working tree (now about 110 changed paths on top of `8fdf311`).
* **Why it matters:** production must run a named, reproducible revision; nothing may be committed without your say.
* **Recommended:** yes: branch `release/native-1.0.0`, one commit, tag `lms-ah-v1.0.0-native` (proposals; you may change them); no push unless you say so.
* **If approved:** the commit scope and exclusions you confirm are used. **If rejected:** the candidate stays uncommitted and cannot be deployed from a named revision.
* **Blocks:** production yes.

## What these decisions do NOT do
Approving any of them does not authorize processing a real Moodle backup by itself: that needs the full checklist in `docs/MOODLE_REAL_BACKUP_ACCEPTANCE_CHECKLIST.md` (rights holder, licence, provenance, privacy, retention, scanning, review) and your explicit written go-ahead for that specific backup.
