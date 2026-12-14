# Checklist: receiving and accepting an authorized, user-data-free Moodle backup

Prepared 9 December 2026. **A checklist only. No real Moodle backup has been downloaded, received, converted or imported by anyone on this project, and no part of this checklist has been carried out.** Until every gate below is ticked with evidence and a "VERIFIED WITH REAL MOODLE BACKUP" entry is written in `docs/MOODLE_INTEGRATION_READINESS.md`, no statement of real Moodle compatibility is valid. All earlier Moodle verification (sections 20, 27, 28 of that document) is SYNTHETIC.

Roles used: **Owner** (decides), **Rights holder** (owns or licenses the course; may be the Owner), **Custodian** (holds the original file, named under D6), **Engineer** (runs the conversion), **Reviewer** (a human who completes the review record), **Platform admin** (records the server scan and approval in the trusted store).

Rule 0: never download or use a backup found on the internet, supplied informally, or without the written permission in gate 1. If in doubt, stop and ask the Owner.

## Gate 0: decisions that must already exist (blocking)
| # | Needed | Evidence | State |
|---|---|---|---|
| 0.1 | D6 (original-backup storage, retention, deletion trigger, custodian) approved in writing | register entry in `docs/OWNER_DECISIONS.md` | NOT MET (PENDING) |
| 0.2 | D8 (provenance attribution) answered (deferral is acceptable) | register entry | NOT MET (PENDING) |
| 0.3 | Scanner list approved (ClamAV) and freshness thresholds (decisions 5, 6) | register entry | NOT MET (PENDING) |
| 0.4 | Alert recipient and channel operational; a forced failure produced one received alert (decision 7) | alert received | NOT MET (PENDING) |
| 0.5 | D3 / D4 answers if the course is known to contain source files or embedded video | register entry | NOT MET (PENDING) |
| 0.6 | A separate written go-ahead from the Owner naming THIS backup, its course and its test institution | message or signed page | NOT MET |

## Gate 1: rights holder authorization
| # | Requirement | Evidence | Pass criterion |
|---|---|---|---|
| 1.1 | The Rights holder is a named person or organization, not "unknown" or "the internet" | name, role, contact kept by the Owner | a real, contactable party |
| 1.2 | Written permission to copy, convert and import this course into AgnoHire for the stated institutions | the permission document (kept by the Owner, referenced by id in the review record `grantReference`) | covers conversion and import, not only viewing |
| 1.3 | Scope of the permission: `all-institutions`, `named-institutions` or `internal-only` | the same document | recorded in the review record `rights.grantScope` and respected when the package is placed in the catalogue |
| 1.4 | Whether the permission has an expiry or revocation terms | the same document | the expiry date is recorded and ties to the D6 deletion trigger |

## Gate 2: licence
| # | Requirement | Evidence | Pass criterion |
|---|---|---|---|
| 2.1 | The licence of the course content is identified (for example a Creative Commons licence or a named commercial licence) | licence name and URL | recorded in `rights.licence` / `licenceUrl` |
| 2.2 | Third-party material inside the course (images, texts, videos) is cleared or listed as excluded | reviewer's note against the conversion report | no uncleared third-party item is imported |
| 2.3 | Attribution requirements are written down | `rights.attribution`; D8 decision | if attribution is mandatory and D8 is "defer", the Owner confirms in writing how it is met |

## Gate 3: provenance
| # | Requirement | Evidence | Pass criterion |
|---|---|---|---|
| 3.1 | Where the backup came from, who exported it, when, from which Moodle site and version | handover note | recorded in the provenance file given to the converter (`--provenance rights.json`) and in `source.reference` |
| 3.2 | The exporter used the "course backup" without user data | the Moodle backup settings or the exporter's statement | `moodle_backup.xml` setting `users` is `0` and the converter accepts it (a user-data backup is refused by design) |
| 3.3 | SHA-256 of the original file recorded on receipt, before anything else | hash line in the handover record | later hashes of the stored original match |
| 3.4 | The converter never invents provenance: fields not in the provenance file remain empty and the report says so | conversion report | no value in `rights` the Owner did not supply |

## Gate 4: privacy and personal data
| # | Requirement | Evidence | Pass criterion |
|---|---|---|---|
| 4.1 | Offline inspection of the archive for personal data (readiness section 14), before conversion | Reviewer's written result | no users, enrolments, logs, grades with names, or private messages present |
| 4.2 | Email addresses: default policy `redact`; `keep` only by explicit written decision | conversion report counts | redacted count recorded; no `keep` without the Owner's written reason |
| 4.3 | Names of teachers or authors inside content are listed and judged | reviewer note | a decision recorded for each (kept as attribution, removed, or replaced) |
| 4.4 | The privacy block of `review.json` is completed by a human; every finding has a disposition | `review.json` `privacy` | status `approved` only when each finding is resolved |

## Gate 5: retention (D6)
| # | Requirement | Evidence | Pass criterion |
|---|---|---|---|
| 5.1 | The original `.mbz` is stored only in the D6 location, outside the repository and outside `datasets/` (`*.mbz` is Git-ignored as a safety net, not as the control) | location record | `git status` shows no backup file; the folder is access-controlled |
| 5.2 | The custodian is named and holds the only copy of the original | D6 record | one custodian, one location |
| 5.3 | The deletion date or trigger is recorded for the original, any working copy and the converted package | D6 record | each has a date or trigger |
| 5.4 | Working copies (conversion output, scan input) are created in a scratch location and deleted after the run, with the deletion recorded | run log | no stray copies remain |

## Gate 6: malware scanning
| # | Requirement | Evidence | Pass criterion |
|---|---|---|---|
| 6.1 | The scanner is healthy and its definitions are within the approved threshold at the time of the scan | `check_scanner_health` output | exit 0; definition age within the threshold |
| 6.2 | The server scan is run through the platform (clamd INSTREAM of the package contents), not by hand | scan record in the trusted store (`dataset_scan_records`) | status `clean`, scanner name and version, files scanned, bound to the package SHA-256 |
| 6.3 | Infected, unavailable or inconclusive means STOP: no approval, no import | scan record | only `clean` proceeds; a result is never edited |
| 6.4 | A scan of the converted package is repeated if the package file changes (the approval is bound to the exact bytes) | new scan record | the SHA-256 in the approval equals the file in the catalogue |

## Gate 7: conversion
| # | Requirement | Evidence | Pass criterion |
|---|---|---|---|
| 7.1 | Offline, no network: `docker run --rm --network none ...` with the original mounted read-only, output in a new empty scratch folder outside `datasets/` | command line in the run log | the converter ran with no network and wrote nothing next to the original |
| 7.2 | Command: `python datasets/tools/moodle_convert.py BACKUP.mbz --out OUT_DIR --key KEY [--code CODE] [--version 1.0] [--content-version 1] --provenance rights.json` (default email redaction) | the conversion report (`conversion-report.json` and `.md`) | exit 0, status `converted` or `partial`; `unsupported` is a stop |
| 7.3 | The Moodle version recorded in the report is noted and compared with the Owner's statement | report field | consistent; unexpected layout variants are listed as findings, not ignored |
| 7.4 | The package passes the platform's own validation (the same checks as an import) | catalogue "Package valid" | valid, checksum verified |
| 7.5 | The reviewer completes `review.json` (rights, privacy, unsupported items, "incomplete conversion" acknowledgement) and seals it with `governance_review.py`; the converter itself never approves anything | sealed `review.json` | `review.status` approved only by a human named in the record |

## Gate 8: structural comparison (original course versus imported course)
Done in a browser by the Reviewer, with the original course open in Moodle (or its backup report) beside the imported draft course in AgnoHire, in an **isolated test institution**. Record every row, including differences.

| Item compared | Source (Moodle) | Imported (AgnoHire) | Same / Different / Not carried | Note |
|---|---|---|---|---|
| Course title, code, summary | | | | |
| Number and order of sections / modules | | | | |
| Section titles and hidden sections | | | | |
| Each activity: title, type, order, visibility | | | | |
| Text pages and books (chapters, sub-chapters) | | | | |
| Files and images (count, names, a sample opened) | | | | |
| External links | | | | |
| Embedded or third-party content | | | | |
| Hidden or restricted items (availability rules) | | | | |
| Completion tracking rules | | | | |
| Groups, gradebook, badges, competencies | | | | |
| Counts in the conversion report (modules, sections, lessons, files, links) | | | | |

Pass criterion: every difference is either explained by a listed, accepted limitation (the converter's loss reasons) or logged as a defect and fixed or accepted by the Owner in writing. A silent difference is a failure.

## Gate 9: unsupported content review (D5)
| # | Requirement | Evidence | Pass criterion |
|---|---|---|---|
| 9.1 | Every unsupported or non-converted item in the report is listed with its Moodle type (quiz, SCORM, workshop, forum, lesson, etc.) | `review.json` `unsupported[]` | none missing; counts match the report |
| 9.2 | Each item has a disposition: accepted limitation (with a note on how staff will recreate it), blocked, or removed | the same list | no item left `pending`; any `blocked` item stops approval |
| 9.3 | Completion rules, access restrictions, groups, gradebook, badges and competencies found are listed as not carried | report structure issues | acknowledged, not hidden |
| 9.4 | Features the converter cannot detect (plugin-specific data, group modes, completion details beyond the XML) are discussed with the course owner | note | the owner confirms nothing essential depends on them |

## Gate 10: approval, import and acceptance evidence
| # | Step | Who | Evidence |
|---|---|---|---|
| 10.1 | Source registered as external in the trusted store | Platform admin | registration record matching the package's own recorded source (a mismatch makes the package invalid) |
| 10.2 | Authenticated approval bound to the package SHA-256 and the sealed review record | Platform admin | decision record |
| 10.3 | Package placed in the catalogue folder of the **test** environment only | Engineer | catalogue shows "Review approved"; unapproved copies show unavailable |
| 10.4 | Import by an Institution Admin of the isolated test institution through Dataset Setup and the worker | Reviewer | screenshots: details with warnings, import summary, imported status |
| 10.5 | Staff review and publish; a student account checks curriculum, text, images, files, links and progress | Reviewer | screenshots and the gate 8 table |
| 10.6 | A second institution sees no course (tenant isolation) and a repeat import creates no duplicate | Reviewer | screenshots, database counts |
| 10.7 | Failure behaviour confirmed on this package: a licence withdrawal after queueing fails the job with a readable message, Retry is refused until re-approval, then recovers once | Reviewer | screenshots |
| 10.8 | Result written as a separate entry "VERIFIED WITH REAL MOODLE BACKUP" in `docs/MOODLE_INTEGRATION_READINESS.md`, listing the Moodle version, the differences found and the Owner's acceptance | Engineer, Owner signs | the entry and the signed acceptance |

## Stop conditions (any one ends the procedure; nothing is imported)
Missing or unclear permission; user data present; an infected, unavailable or inconclusive scan; scanner stale or unhealthy; the original found anywhere outside the D6 location; a conversion status `unsupported`; an unresolved privacy finding; an unsupported item left pending; an approval that does not match the package SHA-256.

## Not allowed at any point
Processing a real backup before gates 0 to 2 are met; committing a backup or its package to Git; placing a real package in the production catalogue; enabling strict mode; weakening a governance gate to make a package pass; marking anything approved on behalf of the Owner or the Rights holder; inventing a reviewer, a rights holder, a licence or a grant reference.

## Acceptance sign-off (blank until the procedure has actually been run)
| Item | Name | Date | Reference |
|---|---|---|---|
| Rights holder permission verified | | | |
| Privacy inspection accepted | | | |
| Scan record verified | | | |
| Structural comparison accepted | | | |
| Unsupported-content dispositions accepted | | | |
| Owner accepts the result | | | |

## Coverage review against the UAT-preparation request (9 December 2026)
Reviewed for completeness only; no gate was changed or carried out, and no real backup exists on this project.
| Required element | Where covered | Result of review |
|---|---|---|
| Rights-holder authorization | Gate 0.6, gate 1 | Covered |
| User-data-free backup | Gate 3.2, gate 4.1, converter refusal of user-data backups, stop conditions | Covered |
| Provenance | Gate 3 | Covered |
| Licence | Gate 2 | Covered |
| Privacy review | Gate 4 | Covered |
| Original backup retention | Gate 5 and D6 (Gate 0.1) | Covered |
| ClamAV scan | Gate 6 (server scan through the platform, fail closed) | Covered |
| Platform-admin approval tied to package hash | Gate 6.4, gate 10.1 to 10.3 | Covered |
| Conversion | Gate 7 | Covered |
| Course structure comparison | Gate 8 | Covered |
| Unsupported activity review | Gate 9 | Covered |
| Final acceptance sign-off | Gate 10.8 and the sign-off table | Covered |
Two clarifications added by this review (no gate numbers changed): (a) **UAT is not a substitute** for this procedure; a signed UAT (`docs/MOODLE_CONTROLLED_UAT_PLAN.md`) never authorizes a real backup. (b) The environment for gate 10 must meet the UAT environment checklist (plan section 9), so that the real-backup run happens only in an isolated test institution and never in production or the live development database.
