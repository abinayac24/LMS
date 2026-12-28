# Assessments module: operations and design notes

Separate from Assignments (`coursework.py`). Code: `backend/app/modules/assessments/`, UI: `frontend/src/features/assessments/`.
Coding questions are NOT part of this module (owned by the Coding module).

## Pieces

| Area | Backend file | Notes |
|---|---|---|
| Question bank, versions | `router.py`, `question_store.py`, `rules.py` | Versions are immutable once used; keys live in `question_keys` and are never selected by learner code. |
| Authoring, lifecycle | `authoring.py`, `authoring_rules.py` | Publish freezes (pins) question versions. |
| Student attempts | `learner.py`, `finalize.py`, `grading.py`, `attempt_rules.py` | Server clock and deadline; frozen paper; idempotent autosave (`seq`); submit is idempotent under a row lock. |
| Proctoring | `proctoring.py`, `proctor_rules.py`, `proctor_log.py` | Browser-only, a deterrent. The server counts violations and terminates. `proctor_events` is append-only. |
| Manual grading, gradebook | `grading_staff.py` | Regrades append to `attempt_grade_history`. |
| Integrations | `progress.py`, `calendar_feed.py` | My Progress, calendar, notifications (outbox). |
| Import | `imports.py`, `import_parsers.py` | PDF (pypdf), CSV, Excel (openpyxl). Parsed in the request; the file is not stored, only its SHA-256. Nothing becomes a question until a person approves the draft. |
| Analytics (Phase 7) | `analytics.py`, `analytics_rules.py` | See below. |

## Analytics (Phase 7)

* `GET /assessments/{id}/analytics`: score distribution (ten 10-point bands), mean / median / standard deviation / min / max,
  pass rate, and per question: attempts, answered %, correct %, difficulty, discrimination, quality flags and (for choice
  questions) how often each option was picked, split by the top and bottom 27% of students.
* `GET /assessments/{id}/analytics/export`: the item analysis as CSV (needs `export.data`, formula-safe, audited).
* `GET /question-banks/{id}/reuse`: for each question, the number of non-draft assessments that use it (fixed or via a pool),
  the number of answers, correct % and average score; "never used" questions sort first.
* Population: every finished attempt with nothing waiting for a human, so totals are final. Each attempt counts (a student who
  retakes appears more than once).
* Difficulty `p` = marks earned / marks possible (1.0 = everyone got full marks). Discrimination `d` = `p(top 27%) - p(bottom 27%)`.
  Below 10 attempts `d` is not computed and no quality flag is raised (the numbers would mislead).
* Flags: too easy (p >= 0.9), too hard (p <= 0.2), weak discrimination (d < 0.2), negative discrimination (d < 0),
  often skipped (answered < 50%).
* Capped at the 2000 most recent finished attempts per assessment.

## Section and per-question timers (migration 0051, Phases A-B)

- Authoring: `time_limit_minutes` on a section, `time_limit_seconds` on an item (a pool item's limit applies to EACH picked question). Both are copied (`timeLimitSec`) into the frozen paper at start, so later edits never change a running attempt. Publish is blocked when the section limits add up to more than the overall duration, or a question limit exceeds its section's. With no overall duration the attempt deadline is the sum of the section limits (only when every section has a limit; otherwise the platform default applies).
- Engine: `timing_rules.derive(paper, attempt.timing, started_at, deadline_at, now)` is a pure function. Timeouts are never stored; only explicit `POST /learn/attempts/{id}/advance` moves (`kind=question|section`) are kept in `attempts.timing`. A refresh, reconnect or second device therefore always sees the same position.
- Rules: an assessment with no limit anywhere behaves as before. Otherwise sections run in order and a finished section is locked for good. A section containing a question limit is forward only (question k opens when k-1 closed, by timeout or Next; offline time counts). Other sections allow free movement until the section ends. A section with no limit stays open until the student finishes it or the overall deadline passes. Every end is capped by `deadline_at`.
- API: `GET attempt` and `PUT answers` return `timing` (active section/question, deadlines, locked ids, `finished`). Questions not opened yet (`hidden`) or closed (`locked`) are sent as empty placeholders and their text is not read from the database. `PUT answers` skips closed questions and lists them in `rejected` instead of failing the batch. A timed-out question still accepts the last autosave for 5 s (`GRACE_SECONDS`); a deliberate Next / Finish section gets no grace. When every section has ended the attempt is graded from the saved answers (`time_up`, or `submitted` when the student finished the last section).

## Limits and hardening

* Attempt traffic (autosave and proctor heartbeat) has its own budget `RATE_LIMIT_ATTEMPT_PER_MIN` (default 300 per user per
  window), separate from `RATE_LIMIT_WRITE_PER_MIN`, so a long exam never uses up (or is throttled by) the ordinary write budget.
  Like the other limiter it fails open if Redis is unreachable.
* Plan gate: `assessments`, `question-banks`, `question-imports`, `question-drafts`, `assessment-calendar` and `questions` are
  listed under the `lms_courses` feature in `entitlements/catalog.py`. The gate is still report-only (it records, never refuses);
  enforcement is a separate, later billing phase and needs no change here.
* Tests: `tests/test_assessment_*.py` (pure), `tests/integration/test_assessment_*.py` (lms_test DB). Includes a concurrency test
  (parallel autosaves, simultaneous submits) and the learner key-leak test.

## Known limits / open decisions

* Browser-only proctoring can be bypassed. The UI says so.
* PDF import has no OCR: a scanned PDF is refused with "No text found".
* Retention of attempts and proctor logs, and the student privacy notice, need an owner decision.
* Standalone (non-course) assessments: which admin roles see them is not yet scoped.
* Phase 8 (AI question generation / essay grading) is designed (drafts and `attempt_grades.grader_kind`) but not built.
