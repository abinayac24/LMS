# Offline Moodle content converter (Phase 0 + Phase 1 + Phase 1.1 hardening)

`agnohire-moodle-converter` 0.1.0 converts one Moodle course backup (`.mbz`) into an
`agnohire-course-package` **format 1.0** ZIP and writes a conversion report.

> **Status: internal tool, not production-ready.**
> The offline suite (109 synthetic tests) passes in the backend image. Nothing here has been run
> against a real Moodle backup, and no package from this converter has been imported into any database,
> tenant or institution. See [Known limitations](#known-limitations-and-unresolved-decisions).

Legend used below:

- **Verified**: covered by a passing test in `tests/` (synthetic data only).
- **Implemented**: present in code, not covered by a dedicated test.
- **Unsupported**: not built; the converter reports it or refuses.

## 1. Purpose and architecture

The converter is an independent ingestion adapter.

- It does **not** import from `app/` (a test checks this). It does not touch the database, Redis or storage.
- It never publishes, registers or imports anything. The existing LMS-AH import pipeline remains the only destination, and the converter has not changed it.
- Standard library only. No dependency is installed (`defusedxml` is not used because decision D1 is not approved).

Pipeline (all in `moodle_converter/`):

| Stage | Module | What it does |
|---|---|---|
| extract | `archive.py` | safe extraction of the `.mbz` (gzip tar or ZIP) into a private work folder |
| parse | `xmlsafe.py` | hardened XML parsing |
| read backup | `moodle.py` | structure, settings gate, user-data refusal |
| convert | `convert.py`, `htmlmd.py`, `media.py`, `privacy.py` | Moodle model to an internal course model; HTML to Markdown; email policy |
| emit | `emit.py` | manifest, lesson Markdown, files |
| self-check | `selfcheck.py` | a mirror of the importer's 1.0 manifest rules |
| pack and verify | `pack.py` | deterministic ZIP, then a full re-read |
| report | `report.py` | JSON and Markdown conversion report |
| CLI | `cli.py`, `../moodle_convert.py` | staging, publication, cleanup, exit codes |

## 2. Supported Moodle backup format

- Moodle 2+ (`moodle2`) **whole-course** backups, as gzip tar or ZIP `.mbz`. Verified with synthetic backups built by `tests/fixtures.py`.
- The backup must contain no user data (see [section 9](#9-user-data-and-privacy)).
- Backups made without files (`files.xml` absent) are accepted but are reported as incomplete (see [section 10](#10-content-conversion-statuses)).
- Not supported: other backup types (section or activity backups, `BACKUP_TYPE_UNSUPPORTED`), non-`moodle2` formats (`BACKUP_FORMAT_UNSUPPORTED`).
- **Not tested against real Moodle backups.** The synthetic fixtures were written from the Moodle backup layout as understood, so real exports from other Moodle versions or plugins may differ. Use only synthetic or explicitly authorised backups.

## 3. Supported content mappings

| Moodle | Package |
|---|---|
| course full/short name, summary | course title, code (`--code` or short name), description |
| section (in order) | module (default titles "General" / "Topic N" are reported) |
| section summary | text lesson titled after the module |
| page, label | text lesson (HTML to safe Markdown; images become declared file resources) |
| book | its own section; one lesson per visible chapter; subchapters flattened; hidden chapters excluded and noted |
| resource | document / video lesson, image or txt/csv as a text lesson with the file attached; extra files reported |
| folder | text lesson listing the files, files attached (chunks of 20 resources or fewer) |
| url | link lesson (https only, tracking parameters removed); YouTube/Vimeo become a video lesson |
| embedded YouTube/Vimeo, `<video>` | link / video resource of the lesson, never raw HTML |
| assign | **partial**: instructions and attachments as a text lesson; submission and grading reported as not supported |

HTML to Markdown rules:

- Scripts, styles, forms and inline event handlers are removed. Removals that lose reader-visible content are counted as losses and mark the item `partial`; removing scripts, styles and `mailto:` wrappers is not counted as a loss.
- `javascript:`, `data:` and `file:` links are removed.
- URL credentials and token parameters are stripped.
- Multilang spans, Moodle filters, reference-style images and `@@PLUGINFILE@@` links that are not images are **not** converted. A `@@PLUGINFILE@@` link that cannot be turned into a file is reported (`FILE_LINK_NOT_CONVERTED`).

Only mappings listed here exist. Moodle completion, restrictions, dates, grades, groups and calendar data are not carried over.

## 4. Unsupported activities and reporting

Nothing is silently dropped and no placeholder lesson is created. Each unsupported item gets one record in the report and in the manifest metadata, with `activityType`, `activityId`, `title`, `sourceSection`, `reason`, `severity`, `recommendedAction` and `detail`. Ids carry the activity type once (for example `quiz:27`, not `quiz:quiz:27`).

Every activity listed in the backup appears exactly once in `items`, with the status `converted`, `partial` or `unsupported`.

| Reason | Applies to |
|---|---|
| `ASSESSMENT_NOT_SUPPORTED` | quiz, question bank |
| `PACKAGED_RUNTIME` | scorm, h5pactivity, imscp |
| `REMOTE_TOOL` | lti, bigbluebuttonbn |
| `COLLABORATIVE_ACTIVITY` | forum, chat, choice, feedback, survey, wiki, data, workshop, glossary |
| `ACTIVITY_NOT_SUPPORTED_YET` | lesson |
| `DELEGATED_SECTION` | subsection |
| `UNKNOWN_ACTIVITY` | any other plugin |
| `HIDDEN_IN_SOURCE` | hidden or stealth activities, sections and book chapters |
| `EXCLUDED_FROM_BACKUP` | activities excluded from the backup |
| `MEDIA_MISSING`, `MEDIA_INTEGRITY_FAILED`, `MEDIA_TOO_LARGE`, `MEDIA_TYPE_MISMATCH`, `FILE_TYPE_NOT_ALLOWED`, `NESTED_ARCHIVE`, `FILE_LINK_NOT_CONVERTED`, `RESOURCE_EXTRA_FILES` | problems with individual files |
| `INSECURE_LINK`, `URL_CREDENTIAL_REMOVED`, `INVALID_URL`, `UNSUPPORTED_SCHEME` | link problems |
| `RESOURCE_LIMIT`, `CONTENT_TOO_LARGE` | content over the importer's limits |

**Assessments are not converted.** Quizzes, question banks and their answers are never read into the model (only `module.xml` is read); each quiz is reported as `unsupported` (`ASSESSMENT_NOT_SUPPORTED`). Assignment submission and grading, forums and the other collaborative activities are likewise not converted. Re-create them in the LMS by hand.

## 5. Universal package output structure

```
OUT_DIR/package/manifest.json        format 1.0 manifest (+ extensions.agnohireIngestion)
OUT_DIR/package/lessons/mNN/lNNN.md  lesson bodies (Markdown)
OUT_DIR/package/files/{img,docs,video,data}/fNNN-<slug>.<ext>
OUT_DIR/build/<key>-agnohire-course-package-v<version>.zip  (+ .zip.sha256 sidecar)
OUT_DIR/conversion-report.json / conversion-report.md
```

- The package is **format 1.0**. Format 1.1 is not approved. Extra metadata lives in `extensions.agnohireIngestion`, which the importer accepts, ignores and does not store. It holds package and content version, source id and checksum, converter, rights (`null` unless supplied), review (`pending`), the source of each lesson and file, and the unsupported records.
- The ZIP goes to `build/`, never to `dist/`, so the Dataset Catalogue cannot list it by accident. Promotion is manual and is not done by the converter (see the end of this file).
- Integrity: every file is SHA-256 hashed; `contentSha256` is computed over the canonical manifest plus the file hashes; the finished ZIP is re-read and checked (CRC, entries equal to the package files, per-entry SHA-256, sidecar).
- **Source id:** the manifest and the reports identify the backup only as `backup-<first 12 hex of its SHA-256>`. The backup's file name is never recorded in any output.

## 6. Provenance and licensing limitations

- The converter never invents provenance. Rights are recorded only from `--provenance rights.json` (fields `licence`, `licenceUrl`, `rightsHolder`, `attribution`, `grantReference`, `grantScope`; `grantScope` is one of `all-institutions`, `named-institutions`, `internal-only`). Without the file, `rights` is `null` and the report says so.
- The converter does not verify the supplied values and cannot tell whether a backup may lawfully be reused. Moodle's own file author and licence metadata is not trusted or copied (author names are counted only).
- The field names `rightsHolder`, `grantReference` and `grantScope` exist because the importer refuses keys such as `owner` or `authorization`, even inside `extensions`.
- The importer stores none of this block, so provenance exists only in the package and the report. Rights and ownership decisions (D2) are unresolved.
- Review status is always `pending`. No human review is recorded by the tool.

## 7. Archive security restrictions

The converter refuses with a coded error (exit 2) when any check fails:

- Size, entry count, total expanded size, per-entry size and compression ratio limits (`limits.py`). The ratio is checked per ZIP entry against the DEFLATE-compressed size; stored entries have no ratio to detect and are bounded by the size limits instead. The gzip stream is capped while it is read.
- Path traversal, absolute or drive-style paths, backslashes, control characters, unsafe names and Windows device names (`con`, `aux`, `nul`, `com1`, `lpt9`, ...).
- **Names ending in a dot** (`a.`, `dir./x.xml`), which Windows silently rewrites, and 8.3 aliases (`~1`).
- Symlinks, hard links, devices, FIFOs and sparse entries (see below).
- Exact and case-insensitive duplicates, and file/directory conflicts.
- Encrypted ZIP entries, unknown compression methods, and ZIP entries whose declared sizes disagree with the data.
- Files are written only below the work folder, with `O_EXCL`, and the declared size is enforced.

**Sparse tar:** a GNU sparse member declares a large real size while storing little. `archive.py` refuses any member for which `tarfile` reports `issparse()` (`ENTRY_TYPE_FORBIDDEN`) before reading it. This is verified with a crafted PAX GNU sparse 1.0 member (`test_sparse_tar_member_is_refused_before_it_can_expand`). Only that one construction was tested.

**Network:** the pipeline runs under `netguard.no_network()`, which makes Python-level sockets and DNS raise. This is a **tripwire, not a sandbox**: code that uses `_socket` directly, `socketpair`, `subprocess` or `ctypes` bypasses it. The converter itself does not do those things, but the real boundary is the container: **run it with `--network none`**.

## 8. XML security protections

- UTF-8 only, no NUL, no UTF-16.
- Any `DOCTYPE`, `ENTITY`, `ELEMENT`, `ATTLIST` or `NOTATION` is refused before parsing. This covers billion-laughs and external-entity attacks without `defusedxml`.
- Detection is a byte scan that is then **confirmed by an expat probe** (`xmlsafe._declares_dtd`). The probe raises on the first DTD declaration, so a real DTD is refused, a document that merely contains the text `<!DOCTYPE` inside CDATA or a comment (for example a lesson about HTML) is accepted, and a document the probe cannot parse is refused. The scan still has to match first, so the probe can only relax, never add, a rule that applies to documents without those markers. Verified by `XmlFalsePositiveTests`.
- Incremental parse under size, depth and element limits.

## 9. User data and privacy

**Policy version `2026-12-privacy-1`.** The converter's policy is the following. It is the converter's own default, **not an approved owner decision** (see below).

Refused (exit 2, `USER_DATA_PRESENT`):

- `users` or `anonymize` settings, `*_userinfo` settings, `users.xml` records, enrolments, role assignments, user-area files.
- **User-data XML files, even when the backup declares `users=0`.** A `gradebook.xml`, `grades.xml`, `grade_history.xml`, `logs.xml`, `comments.xml`, `completion.xml`, `badges.xml`, `groups.xml` or `xapistate.xml` that contains `userid` / `user` / `username` records, or an `inforef.xml` with `userref/user`, is refused. The refusal names the files (up to 10) and a count; it never prints their contents. The list of files is derived from the Moodle layout as understood and is not verified against real backups.

Handled in content:

| Item | Behaviour |
|---|---|
| Plain-text email addresses in page, book, label, resource and similar content | replaced by `[email removed]` (default `--email-policy redact`) |
| Addresses on reserved documentation domains (`example.com/net/org/edu`, `*.example`, `*.invalid`, `*.test`, `*.localhost`) | kept |
| Addresses inside fenced code blocks and inline code spans | kept, and counted as `EMAIL_IN_CODE_KEPT` for reviewers |
| `mailto:` links | link removed, text kept, address never copied |
| File author names | counted, never written |
| The backup's file name | never written; replaced by `backup-<sha256[:12]>` |
| Reports | counts only; never an address or an author name |
| Phone numbers, national ids, other personal identifiers | **not detected** |

`--email-policy keep` is an explicit operator opt-out: addresses are copied and the report still counts them. Redaction is on by default because the source backup is never modified and the conversion can be re-run.

**Owner decisions pending (not decided by this tool):** whether redaction should be the default, whether phone numbers or identifiers should be detected, and whether addresses inside code should also be redacted. Redaction is a best-effort pattern match and does not guarantee a package free of personal data; a human review is still required.

## 10. Content conversion statuses

Every discovered activity has one status:

| Status | Meaning |
|---|---|
| `converted` | all of its content that the converter understands was carried over |
| `partial` | a lesson was produced but content was lost (for example a file that was not allowed, a missing image, a dropped extra file such as `script.sh` in a folder, or an assignment's submission/grading) |
| `unsupported` | no lesson was produced; see [section 4](#4-unsupported-activities-and-reporting) |

Losses are charged to the item being converted, so `folder` losing one file and a `page` with a missing image are `partial`, not `converted`. Hidden book chapters are excluded on purpose; the book stays `converted` with a note.

**Completeness** (`report.completeness`): `complete` is true only when every item is `converted` **and** there are no structure issues. The Markdown report opens with a COMPLETE or INCOMPLETE banner. **A successful run (exit 0) does not mean everything converted**; it means a verified package was published. Always read the banner and the partial and unsupported lists.

Structure issues are backup-level problems:

- `FILES_INDEX_MISSING` (error): the backup has no `files.xml` although it should; every referenced file is then missing and each missing resource is reported individually.
- `FILES_NOT_INCLUDED` (warning): the backup says it was made without files (`include_files=0`).
- A course-summary file that cannot be carried over is also listed.

Each missing resource or unresolved reference is reported (`MEDIA_MISSING`, `FILE_LINK_NOT_CONVERTED`, ...); none is silently ignored.

## 11. Failure recovery and cleanup

The run is staged:

1. Extraction, conversion, emission, ZIP build and verification all happen in a private temporary folder (`mbz-stage-*`).
2. Only after the self-check, the ZIP verification and the accounting pass is the result copied to `OUT_DIR/package` and `OUT_DIR/build`.
3. The published copy is verified again; if that fails it is removed.
4. The staging folder is always removed. Any exception is caught, a report is written where possible, and nothing resembling a package is left behind.

A failed run leaves at most the report files (`conversion-report.json/.md`) and no `package/` or `build/`. Only what the run itself created is ever removed. `OUT_DIR` must be new or empty, nothing existing is overwritten, and a non-empty folder is a usage error that writes nothing. Verified by `FailureRecoveryTests` (failed self-check, failed verify, exception during build, failure while publishing, existing files preserved).

In an error report only the exception type name is recorded. Set `MOODLE_CONVERT_DEBUG=1` to print a traceback to stderr (it may include local paths).

## 12. Deterministic generation

Converting the same backup bytes with the same options twice produces the same ZIP SHA-256, `contentSha256`, sidecar and package tree, and the same report apart from `generatedAt`. Verified by `test_output_is_deterministic`, which uses the same file name and content for both runs.

- ZIP entries are sorted, with a fixed timestamp, mode 0644, a fixed creating system and deflate level 9.
- Keys are stable (`m01`, `m01-s01`, `m01-l001`) and source order is preserved.
- The package contains no clock value (`exportedAt` comes from the backup date). Only the report carries a generation time.
- The backup file name does not affect the output.
- The ZIP is deterministic for a given Python/zlib build. A different zlib may produce different compressed bytes; per-file SHA-256 and `contentSha256` are unaffected.
- Only runs in the same environment were compared. Other Python versions or platforms were not tested.

## 13. CLI usage and arguments

```
python datasets/tools/moodle_convert.py BACKUP.mbz --out OUT_DIR --key KEY \
    [--code CODE] [--version 1.0] [--content-version 1] [--provenance rights.json] \
    [--email-policy {redact,keep}]
```

| Argument | Meaning |
|---|---|
| `backup` | the `.mbz` file (synthetic or authorised) |
| `--out` | new or empty output folder, outside `datasets/` |
| `--key` | dataset key: lowercase letters, digits and hyphens (2 to 63 characters, starting with a letter or digit) |
| `--code` | course code (uppercase letters, digits, hyphens); default derived from the Moodle short name |
| `--version` | package version for the ZIP name, `N.N`, default `1.0` |
| `--content-version` | integer, at least 1, default 1 |
| `--provenance` | JSON file with the rights fields in [section 6](#6-provenance-and-licensing-limitations) |
| `--email-policy` | `redact` (default) or `keep` |

Exit codes:

| Code | Meaning |
|---|---|
| 0 | converted: a verified package was published. The report says COMPLETE or INCOMPLETE; the CLI prints INCOMPLETE on stdout when it is |
| 1 | usage error (bad arguments or unusable output folder); nothing written |
| 2 | refused: unsafe or unusable backup (a refusal report is written) |
| 3 | failed validation: a package was built but did not pass its own checks; nothing published |
| 4 | internal error: unexpected exception; nothing published, an error report is written where possible |

## 14. Output and report interpretation

`conversion-report.json` (machine-readable) and `conversion-report.md` (reading copy) contain:

- `status`: `converted`, `refused`, `failed_validation` or `error`; `published`; the failure or refusal code.
- `source`: `backup-<hash>` label only.
- `completeness`: `complete`, counts of converted / partial / unsupported, `structureIssues`, and a statement. Treat anything but `complete: true` as needing review.
- `items`: one entry per discovered activity with its status, `lossCount` and `losses`.
- `unsupported`: the records described in [section 4](#4-unsupported-activities-and-reporting).
- `warnings`, `files` (file statistics), `counts`.
- `privacy`: policy version and counts of redacted addresses, documentation-domain addresses kept, addresses kept in code and kept by policy (counts only).
- `rights`: what the operator supplied, or `null`.

`report.output` is absent on an error. A report describes this run only; it is not a record of review or approval.

## 15. Known limitations and unresolved decisions

- **Not production-ready.** It is an internal tool, verified only against synthetic backups.
- **No database-backed import has been performed.** A database-free replay of the importer's own validation functions (`tests/test_importer_compat.py`) accepts the converter's output and rejects four deliberately broken variants. It does not exercise the import job, storage, tenant or worker.
- **Format gap:** format 1.1 (provenance, programming extensions, embedded video) is not approved; output is 1.0.
- **Compatibility:** not claimed. Only the mappings in [section 3](#3-supported-content-mappings) exist. Assessments, collaborative activities, packaged runtimes and remote tools are not converted.
- **Real backups:** untested. Moodle versions, plugin layouts and the user-data file list may differ.
- **Content rendering:** multilang spans (`<span lang>`, `{mlang}`) are not filtered, so every language is kept. Filters (TeX, glossary auto-link, embed filters) are not applied. Labels become standalone lessons. Section summaries become a lesson.
- **Privacy:** redaction handles email addresses only; phone numbers and other identifiers are not detected, and text inside images or files is not inspected.
- **Network guard:** a tripwire only. Container isolation (`--network none`) is the boundary.
- **Resource limits** are fixed in `limits.py`; they are generous multiples of the import policy.
- **Windows names:** trailing dots and device names are rejected; other Windows or filesystem aliasing (for example NTFS alternate streams) was not tested beyond `:` being refused.

Decisions (from `docs/UNIVERSAL_CONTENT_INGESTION_ARCHITECTURE.md` §8). None is approved; the privacy policy in section 9 is an additional pending owner decision:

| Decision | Status | Effect here |
|---|---|---|
| D1 `defusedxml` | not approved | standard library parser with DTD refusal and limits |
| D2 provenance/rights | not approved | only operator-supplied values, recorded in extensions, never invented |
| D3 programming extensions | not approved | `.c`/`.py`/... source files are refused as `FILE_TYPE_NOT_ALLOWED` |
| D4 embedded video | not approved | embeds become link/video resources, no iframes |
| D5 unsupported-activity policy | not approved | report-only, no placeholder lessons |
| D6-D8 | unresolved | not implemented (no catalogue integration, publication or storage changes) |

## 16. Offline execution requirements

- Python 3.11 or newer, standard library only. There is no Python on the host machine used in development; the tool and tests were run in the `agnohire-lms-backend` image (Python 3.12).
- Run in a throw-away container with **no network**, a read-only source and backup, and a scratch output folder outside `datasets/`:

```
MSYS_NO_PATHCONV=1 docker run --rm --network none --read-only --tmpfs /tmp:rw,size=2g \
  -e PYTHONDONTWRITEBYTECODE=1 \
  -v "<repo>/datasets/tools:/tools:ro" -v "<folder with backup>:/in:ro" -v "<scratch>:/out" \
  agnohire-lms-backend python /tools/moodle_convert.py /in/course.mbz --out /out/result --key my-course
```

- Staging uses the container's temporary folder, which needs room for the expanded backup (up to the limits in `limits.py`).
- The backup's contents are untrusted input. The converter does not execute anything from it.

## 17. Running the synthetic tests

The tests use synthetic backups only and need no network, database or Redis. From `datasets/tools`:

```
python -m unittest discover -s moodle_converter/tests -t .
```

In the backend image (read-only source):

```
MSYS_NO_PATHCONV=1 docker run --rm --network none --read-only --tmpfs /tmp:rw,size=2g \
  -e PYTHONDONTWRITEBYTECODE=1 -v "<repo>:/repo:ro" -w /repo/datasets/tools \
  agnohire-lms-backend python -m unittest discover -s moodle_converter/tests -t .
```

109 tests: `test_archive` (15), `test_convert` (13), `test_hardening` (55), `test_htmlmd` (14), `test_importer_compat` (6), `test_xml` (6). `test_importer_compat` reads the backend source under `backend/` (read-only, with dummy environment values, no connection) and **skips** itself when the backend is not next to the converter; a skipped run does not verify importer compatibility. The expected values in the tests were written from the code and from the Moodle layout as understood; they have not been checked against real backups.

## Promotion (after human review, not automated)

1. Review `conversion-report.md`, the partial and unsupported lists, the privacy counts and the package content.
2. Copy the reviewed package into `datasets/courses/<key>/`.
3. Build it with `build_dataset.py`, which writes the ZIP and sidecar into `dist/`.
4. Validate it with the backend's import validation.

The converter does none of these steps, and none has been done for any converted package.

## 18. Phase 2 handoff: governance review template and identifier flagging

- After a successful conversion the CLI also writes `review.template.json` into the output directory (the report's `output.reviewTemplate` and `output.governanceStatus`). It is UNAPPROVED: every decision is pending, malware is `pending`, no seal. The converter can never approve a package.
- Unsupported activities now carry ids `U001...`; privacy identifier findings carry `P001...`. Both must be dispositioned in the review.
- Phone numbers, national ids, payment cards (Luhn) and labelled roll/student/employee numbers are FLAGGED (`PERSONAL_IDENTIFIER_FLAGGED`), never altered or deleted, and only kind and location are stored. Heuristic: no finding is not proof of no personal data. Findings are capped at 500 with a counter.
- Next steps are manual: complete the review, run `datasets/tools/governance_review.py scan` (needs ClamAV, exit 5 if absent) and `seal`, then place the result as `review.json` beside the ZIP. See `docs/MOODLE_INTEGRATION_READINESS.md` section 17.
- Tests: 135. Scanner stand-in tests need an executable `/tmp` (`--tmpfs /tmp:rw,exec`); otherwise they skip.

## 19. Phase 3 note

Handing the output to the catalogue now also needs the platform steps in `docs/MOODLE_INTEGRATION_READINESS.md` section 18 (register source, server scan, authenticated approval). A sealed `review.json` alone no longer makes a package importable. `governance_review.py scan` remains an optional offline pre-check; the server's own scan is what the gate uses.
