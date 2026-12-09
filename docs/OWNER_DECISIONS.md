# AgnoHire LMS-AH: owner decision sheet and deployment authorization gate

Prepared 8 December 2026. The owner-friendly form for answering is `docs/OWNER_DECISION_PACKAGE.md`; answers are recorded here. **This is the single approval sheet.** It supersedes the decision table in section 2 of `docs/PRODUCTION_DEPLOYMENT_RUNBOOK.md`.
Every status below is **PENDING**: no written authorization from the owner has been received for any item. Claude has not decided anything, and nothing here is approved until you
write your decision in the "Decision record" column (or in a message that you identify as your written authorization, which is then copied here).

How to answer: for each row write APPROVED / REJECTED / CHANGED-TO "...", your name, the date, and where the written authorization is kept.
"Native-only" means deploying the platform with the three native packages (python-fundamentals, java-basics, c-programming) and no Moodle-derived imports.

## A. The thirteen decisions
| # | Decision required | Recommended option | Security implications | Blocks native-only deployment? | Blocks Moodle acceptance? | Decision owner | Status | Decision record |
|---|---|---|---|---|---|---|---|---|
| 1 | **D3** May institutions upload/download `.c .h .py .java` source files as course files? | Approve download-only for those four types | Widens the file allow-list; files are stored and downloaded only, never executed or rendered; each is malware-scanned on import. Refusing keeps source-file courses unimportable | No | Only for a course that contains source files | Product owner | PENDING | |
| 2 | **D4** May courses embed video from outside providers? | No for the first release; opt-in per institution later | Embeds load third-party content (tracking, CSP loosening). Off keeps video as links only | No | Only for a course that embeds video (it imports with links) | Product owner, security advising | PENDING | |
| 3 | **D6** Where are original Moodle backups stored, for how long, and who deletes them? | Outside the repository and `datasets/`; a fixed retention you choose; deleted at licence expiry; never committed | Original backups may hold personal data and licensed content; uncontrolled copies are a privacy and licence risk | No | **YES, absolutely: no real backup may be handled before this is decided** | Data owner / compliance | PENDING | |
| 4 | **D8** Store dataset provenance and rights in the database and show attribution to users? | Defer unless attribution is a release promise | Storing needs a reviewed migration and importer change; deferring keeps provenance only in the package review record | No | No (rights evidence is required regardless, as in item 3 of runbook 3.5) | Product owner, legal advising | PENDING | |
| 5 | **Approved malware scanner list**: is ClamAV (clamd, signatures kept fresh by freshclam) the only approved scanner, and who may add another? | ClamAV only; adding one needs your written approval and a code change | A clean result means no known signature, not proof of safety. A single scanner is a single point of failure, which is why scanning fails closed | No (native packages are pinned, not scanned for approval) | **Yes** (every external package needs a clean server-side scan) | Security owner | PENDING | |
| 6 | **ClamAV freshness thresholds**: maximum age of the loaded definitions (warning / critical) | Warn at 48 h, critical at 72 h | Too lax: new malware undetected. Too strict: weekend false alarms. Imports fail closed either way | **Yes** (your gate requires it approved) | Yes | Operations owner, security advising | PENDING | |
| 7 | **Monitoring alert recipient and channel** (who is told, by which mechanism, from which scheduler) | A named operations mailbox plus one named on-call person; a cron job or Task Scheduler entry on the production host running `check_scanner_health` as in runbook 3.4 | Without it a failed or stale scanner is noticed only when someone tries an import | **Yes** (must be operational, not just named) | Yes | Operations owner | PENDING | |
| 8 | **CI provider**: which provider will host the automated pipeline (readiness 23.6)? | The provider your organisation already uses for source hosting | None chosen: all checks stay manual and depend on the release engineer | No (accepted risk for a supervised first release) | No | Engineering owner | PENDING | |
| 9 | **Proposed migration 0024** (remove UPDATE/DELETE/TRUNCATE on the four governance tables from `lms_app`): apply it? | Approve, applied in the same window as 0022/0023 | Defence in depth: append-only is already enforced by triggers; 0024 removes the privilege too. Trialled on an isolated database: governance tests pass. Declining leaves things as today (safe) | No (either answer allows deployment, but the answer fixes the migration head: 0023 or 0024) | No | Engineering owner, security advising | PENDING | |
| 10 | **SETTINGS_ENCRYPTION_KEY** configuration and rotation policy: approve an explicit Fernet key generated and held by you, backed up apart from the database, and the rule "rotation means re-entering stored SMTP passwords" | Approve; key set in the production `.env` before the first start | Protects stored SMTP passwords and queued credentials independently of the JWT secret. Loss of the key = those secrets unreadable. Rotation without re-entry makes them unreadable (visible as `SETTINGS_SECRET_UNDECRYPTABLE`) | **Yes** | Yes (same stack) | Security owner | PENDING | |
| 11 | **Staging environment**: may one exist, and may it hold a restored copy of production data? | Yes, a staging host with synthetic data; production data only after a separate written approval of who may access it | A second host with real data doubles the exposure. No staging means the first production start is also the first full-stack start | No, if you explicitly accept a supervised first start without staging (record that acceptance here); otherwise yes | No | Owner, data protection advising | PENDING | |
| 12 | **Strict-mode activation** (`DATASET_CLASSIFICATION_STRICT`) | Leave OFF at launch; revisit after all native packages are pinned in production and `check_strict_readiness` passes there | ON blocks unknown, marker-free packages until pinned; OFF lets them import as native. Must stay OFF until you approve | No (stays OFF) | No | Security owner | PENDING (stays OFF) | |
| 13 | **Production release approval** for the frozen candidate, native-only scope | Conditional approval once every "Yes" in the native-only column is decided and section C passes | Approving authorises only the steps of the runbook, native-only; it does not authorise Moodle-derived imports | **Yes** | Yes (separate approval needed for Moodle scope) | Owner | PENDING | |

Additional authorization needed (not one of the thirteen):
| # | Decision required | Recommended | Implication | Blocks native-only deployment? | Status | Decision record |
|---|---|---|---|---|---|---|
| 14 | **Commit and tag of the release candidate.** The candidate is about 91 uncommitted paths on top of HEAD `8fdf311`; deployment must come from a named revision. May Claude (or you) create the commit and tag? | Yes, one commit on a release branch, then tag, then rerun the manifest and compare | Without a commit "what runs in production" is not reproducible from Git. Claude will not commit or push without your written instruction | **Yes** | PENDING | |

## B. What is NOT allowed until the stated approvals exist
* Any Moodle-derived import, any handling of a real Moodle backup, and any claim of real Moodle compatibility: prohibited until item 3 (D6), rights clearance (written statement from the content owner), items 5 to 7, and a completed real Moodle acceptance run. Moodle acceptance status today: **PENDING; no `.mbz` is in the workspace; nothing was downloaded or processed.**
* Strict mode: stays OFF until item 12 is approved in writing.
* Anything marked "Yes" in a blocking column: the deployment does not start.

## C. Deployment authorization gate for a native-only deployment
Deployment may begin only when EVERY line is ticked by the named person, in this order. State today (8 Dec 2026) is in brackets.
| # | Gate | Evidence required | Who confirms | State today |
|---|---|---|---|---|
| 1 | Owner approves the production release (item 13) | written approval | Owner | NOT MET |
| 2 | Release candidate frozen and identified (item 14; manifest digest recorded; rerun after commit and compared) | commit id, tag, manifest digest | Release engineer | NOT MET (uncommitted; manifest is reproducible) |
| 3 | Encryption key configured and verified (item 10; runbook 3.1 step 3 prints `explicit key active`) | check output in the deployment log (no key value) | Security owner | NOT MET |
| 4 | Database credentials configured (runbook 3.2; strong `LMS_OWNER_PASSWORD`/`LMS_APP_PASSWORD`/`POSTGRES_PASSWORD`; `DATABASE_URL` consistent) | `config -q` renders; after first start both roles log in with the new passwords and the development passwords are refused | Operations owner | NOT MET (needs the production `.env`) |
| 5 | ClamAV freshness threshold approved (item 6) | written values | Operations owner | NOT MET |
| 6 | Alert recipient and monitoring mechanism operational (item 7; forced failure produced one alert) | alert received, then recovery | Operations owner | NOT MET |
| 7 | Production backup and restore prerequisites satisfied (backup storage outside the host disk; verified dump and files archive; scratch restore `REHEARSAL OK` ON THE PRODUCTION HOST) | `SHA256SUMS`, rehearsal output | Operations owner | NOT MET (rehearsed on the development host only) |
| 8 | Production host ready (runbook section 4, every row) | completed table | Operations owner | NOT MET (host not provided) |
| 9 | Migration review approved (0022/0023 per readiness 23.3; item 9 answered) | signed review | Engineering owner | NOT MET (review done, approval not given) |
| 10 | Supervised deployment and rollback arrangements confirmed (named observer, runbook step 14, previous-state backup in hand) | names, time window | Owner | NOT MET |
| 11 | Staging decided (item 11) | written decision or explicit acceptance of a supervised first start | Owner | NOT MET |
| 12 | Strict mode confirmed OFF in the production `.env` (`DATASET_CLASSIFICATION_STRICT=false`) | `env` check in both services | Release engineer | WILL BE OFF BY DEFAULT |
After the deployment, items 8 to 13 of the runbook (health, self-test, tenant isolation, native import, monitoring, rollback readiness) must pass before the release is declared complete.
