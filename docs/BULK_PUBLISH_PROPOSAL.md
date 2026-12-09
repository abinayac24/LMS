# Bulk publishing for imported courses: technical proposal

Status: **PROPOSAL ONLY. Nothing here is implemented and it needs owner approval before any work starts.**
Context: after a governed Moodle/dataset import, every course and lesson is a draft. Today a staff
member with `course.publish` publishes lesson by lesson (draft/publish), then the course. For a
50-lesson import that is many clicks. This document describes a safe way to shorten it.

## 1. Scope

One new staff action: "Publish all reviewed lessons of this course, then the course" for **one course
at a time**, plus an optional multi-course form that is the same action repeated. No new student
behaviour; nothing is published automatically by the import or the worker.

## 2. Staff authorization

* Required: `course.publish` on that course (the existing `ResourceRef("course", id)` check), and
  `course.content.manage`. Faculty and Course Instructor do not hold `course.publish`, so they cannot
  run it unless an administrator has explicitly given a custom role that permission. Nothing is
  granted by this feature.
* A multi-course request checks the permission per course; a course the caller cannot see or publish is
  reported as `FORBIDDEN`/`NOT_FOUND` in the result and never touched.
* Rate-limited like the other write endpoints; maximum 25 courses and 500 lessons per request.

## 3. Mandatory review completion

Publishing is allowed only for lessons that a human has marked reviewed. Proposed: a per-lesson
`reviewed_at/reviewed_by` on the draft (or reuse of the review flags the converter already emits),
set through the existing lesson editor. The bulk action:

1. refuses the whole request (`REVIEW_INCOMPLETE`, 422) when any lesson in scope is not reviewed, and
   lists those lessons, **or**, if the owner prefers, publishes only the reviewed ones and reports the
   rest as skipped. This is an owner decision (default recommended: refuse the whole course).
2. never marks lessons reviewed on the caller's behalf.

## 4. Unsupported content

Lessons whose type or content the platform cannot present (converter `unsupported` markers,
placeholder lessons, missing resources) are **never** published by the bulk action. They appear in the
preview as `UNSUPPORTED` with the reason. The course is published only when at least one lesson is
published and no in-scope lesson is `UNSUPPORTED`-and-unresolved, unless the owner decides unsupported
placeholders may stay as drafts while the course goes live (then they remain drafts and are invisible
to students, as today).

## 5. Preview first, then confirm

`POST /courses/{id}/publish-all/preview` (read-only) returns counts and per-lesson outcome
(`will_publish`, `already_published`, `not_reviewed`, `unsupported`, `blocked`), the course
blockers the single publish already enforces (importing, quarantined, archived) and a
`planDigest`. `POST /courses/{id}/publish-all` requires `confirm: true` and the same `planDigest`;
if the course changed in between the call is rejected (`STALE_PLAN`, 409). The UI shows the preview
in a confirmation dialog with the counts before enabling the button.

## 6. Partial failure

* Per course: one transaction that takes the existing `SELECT ... FOR UPDATE` on the course row,
  re-evaluates the plan and publishes all lessons plus the course status together. Either the whole
  course is published or none of it (all-or-nothing per course).
* Per request with several courses: courses are independent; the response lists each course as
  `published | skipped | failed` with a code. One failure never rolls back another course that
  already committed, and the response says so explicitly. A failed course is retryable.
* Idempotent: repeating the request publishes nothing twice (already-published lessons are skipped,
  no extra revisions, no duplicate audit rows for unchanged lessons).

## 7. Audit logging

One `lms.course.bulk_published` event per course (actor, course, counts per outcome, `planDigest`,
request id) in addition to the existing per-lesson `lms.lesson.published` and
`lms.course.published` events, so a single-lesson history is unchanged. Refusals write
`auth.permission_denied` or a business-rule failure audit like the existing publish endpoints.
No lesson content is written to the audit log.

## 8. Rollback

* Lesson revisions already exist: each published lesson can be rolled back individually.
* Course-level: the existing `unpublish` hides the course from students at once and keeps content and
  history. A "bulk unpublish" is **not** proposed; the course `unpublish` is the emergency switch.
* The bulk audit event records the lesson revision ids it created so an administrator can revert
  exactly that set (a support script, not a new UI, in the first release).

## 9. Tenant isolation

All reads and writes run in the caller's tenant session with forced RLS; no cross-tenant id can be
resolved (a foreign course id is `404`). The request carries ids only; the server never trusts
tenant ids from the body. Tests must include a second tenant whose course id is submitted and must
remain untouched.

## 10. Governance and import interaction

The action does not alter dataset governance. It refuses courses still being imported or in
quarantine (the same guards as single publish), and it never calls the importer, so a package that is
revoked or not approved cannot be republished through it.

## 11. Test plan (when approved)

Authorization matrix (Admin allowed; Faculty, Course Instructor, Department Head and a custom role
without `course.publish` refused; a custom role with it allowed); unreviewed lessons; unsupported
lessons; stale plan; partial multi-course failure; idempotent repeat; audit rows; foreign tenant;
importing/quarantined course refused; browser flow at 390px and desktop with the confirmation dialog.

## 12. Decisions needed from the owner

1. Refuse the whole course when any lesson is unreviewed, or publish reviewed ones only?
2. May a course go live while unsupported placeholder lessons stay draft?
3. Is a multi-course request wanted in the first release, or single course only?
4. Should the permission stay `course.publish`, or is a separate `course.publish.bulk` wanted?
5. Is a per-lesson "reviewed" flag acceptable (small additive migration, needs its own approval)?
