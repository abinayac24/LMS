# AgnoHire LMS-AH: owner decision tracker (14 existing + 3 new)

Prepared 9 December 2026. **Nothing in this tracker is approved.** Every status is PENDING, every date is blank, and every "Recommended" entry is the engineering recommendation only. A decision exists only when the owner writes `APPROVED`, `REJECTED` or `CHANGED TO: ...` with a name, date and where the written authorization is kept, in `docs/OWNER_DECISIONS.md` (the register that counts). The original 14 decisions, their wording and their numbering are preserved there and in `docs/OWNER_DECISION_SUMMARY.md`; this file only adds dependencies and the three gates.

Owner column: the person who decides is `[OWNER, to be named]` for every row (no name has been given to engineering). "Blocks" columns: **UAT** = controlled UAT on synthetic content; **Real** = real Moodle acceptance (one authorized backup, isolated test institution); **Prod** = production availability (native-only unless stated).

## A. Existing decisions (numbers as in the register)
| # | ID | Decision | Recommended option | Status | Date | Depends on | UAT | Real | Prod |
|---|---|---|---|---|---|---|---|---|---|
| 1 | D3 | Downloadable source files (`.c .h .py .java`) | Approve download-only for the four types | PENDING | | none (a small follow-up engineering task if approved) | No | Only if the real course has such files | No |
| 2 | D4 | Embedded third-party video | No for the first release; per-institution opt-in later | PENDING | | none | No | Only if the real course embeds video | No |
| 3 | D6 | Original backup storage, retention, deletion, custodian | Outside the repository and `datasets/`; a retention period the owner chooses; delete when permission ends; one named custodian | PENDING | | the owner naming a custodian and a retention number | No | **Yes** | No (needed before any Moodle content in production) |
| 4 | D8 | Provenance and rights shown as attribution | Defer unless attribution is a release promise (a recorded "deferred" is valid) | PENDING | | the licence of the real course (checklist gate 2) | No | Answer must be recorded | No |
| 5 | n/a | Approved malware scanner list | ClamAV only | PENDING | | none | No (live ClamAV container already used) | **Yes** | No |
| 6 | n/a | ClamAV freshness thresholds | Warn 48 h, critical 72 h | PENDING | | #5, #7 | No | **Yes** | **Yes** |
| 7 | n/a | Alert recipient and channel | One named operations mailbox plus one on-call person; scheduled `check_scanner_health` | PENDING | | the owner naming recipients; #6 | No | **Yes** | **Yes** |
| 8 | n/a | CI provider | The provider already used for source hosting | PENDING | | none | No | No | No (accepted risk for a supervised release) |
| 9 | n/a | Migration 0024 (revoke DML on governance tables) | Approve, in the same window as 0022 and 0023 | PENDING | | migration review; no migration is applied by this work | No | No | No (decides head 0023 or 0024) |
| 10 | n/a | `SETTINGS_ENCRYPTION_KEY` and rotation rule | Approve; key generated and held by the owner | PENDING | | owner generates the key (engineering never sees it) | No | Yes on a production-class host | **Yes** |
| 11 | n/a | Staging environment | Yes, with synthetic data; production data only by a separate written approval | PENDING | | none | No (UAT environment is separate, see N1) | No | No, if a supervised first start is accepted in writing |
| 12 | n/a | Strict-mode activation | Leave OFF at launch; revisit after native packages are pinned in production | PENDING | | native packages pinned; readiness check passes in production | No (stays OFF) | No | No (stays OFF) |
| 13 | n/a | Production release approval (native-only) | Conditional approval once every "Yes" in the Prod column is decided and the register's section C gates pass | PENDING | | #6, #7, #10, #14 and register section C; Moodle needs its own separate approval | No | Yes (its own approval) | **Yes** |
| 14 | n/a | Commit and tag authorization | Branch `release/native-1.0.0`, one commit, tag `lms-ah-v1.0.0-native` (proposals only); no push unless told | PENDING | | owner confirms commit scope and exclusions | No | No | **Yes** |

## B. New decisions raised by the UAT preparation
These three were not in the register and are not yet added to it; the owner may copy them there. (An earlier summary line listed "strict-mode after UAT" as a new decision; that is already existing decision 12 and is not counted twice.)

| # | ID | Decision | Recommended option | Status | Date | Depends on | UAT | Real | Prod |
|---|---|---|---|---|---|---|---|---|---|
| 15 | N1 | **Controlled UAT go-ahead**: scope, a dedicated UAT environment, synthetic content only, named testers and dates, and an owner who accepts the result | Approve UAT on synthetic content in a dedicated non-production environment; testers named by the owner | PENDING | | named testers; a prepared environment (plan section 9); N2 only if faculty-with-grant rows are wanted | **Yes** | No (UAT does not authorize a real backup) | No |
| 16 | N2 | **Explicit faculty publishing**: may an administrator create a custom role containing `course.publish` for named UAT faculty (tenant, campus, department, program, batch or section scope; not course scope)? | Not by default. Approve only if the owner wants rows F2-01 to F2-03 run, for named people, with the grant recorded and later removed | PENDING | | N1; the Institution Admin performs and records the grant | Only for rows F2 | No | Policy question before real use |
| 17 | N3 | **Bulk publishing** (`docs/BULK_PUBLISH_PROPOSAL.md`), including its five sub-decisions: B1 refuse the whole course vs publish reviewed lessons only; B2 may a course go live with placeholder lessons still draft; B3 single course only vs multi-course in the first release; B4 keep `course.publish` or add `course.publish.bulk`; B5 accept a per-lesson "reviewed" flag (a small additive migration needing its own approval) | Do not implement before UAT feedback on single-course publishing; then approve single-course, refuse-whole-course-if-unreviewed, keep `course.publish`, no flag | PENDING | | UAT results; B5 would also need a migration approval | No | No | No |

Package format 1.1 (`docs/PACKAGE_FORMAT_1_1_PROPOSAL.md`) is a proposal that is neither implemented nor numbered as a decision here; it stays unapproved.

## C. What each gate needs (read from the Blocks columns)
* **Controlled UAT can start** after N1 (with named testers and a prepared environment). No other decision blocks synthetic-only UAT.
* **Real Moodle acceptance** needs: #3 D6, #4 D8 recorded, #5, #6, #7, plus #1/#2 if the course has source files or video, #10 on a production-class host, and a separate written go-ahead naming the specific backup (checklist gate 0.6).
* **Production (native-only)** needs: #6, #7, #10, #13, #14 and the register's section C gates; #11 decided or a supervised start accepted in writing; #12 stays OFF.

## D. Record keeping
For each decision the owner writes in the register: `Decision: ______  Name: ______  Date: ______  Written reference: ______`. Engineering will not fill these fields, will not infer approval from silence or a verbal remark, and will not treat the completion of this tracker as a decision.
