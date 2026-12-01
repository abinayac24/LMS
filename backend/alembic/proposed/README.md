# Migration `0011b` (APPROVED; moved to `alembic/versions/`)

> Status: reviewed, rehearsed on a restored copy of the dev database, and applied to development.
> Other environments: run `inspect_course_instructor_grants.sql` first, back up, then deploy normally.

(Original review notes follow.) `0011b_course_instructor_grants.py` moves Sprint-1A course instructors from the `faculty` role to the
`course_instructor` role (course.view, course.update, course.content.manage). It now lives in `alembic/versions/` (down_revision `0011a`).

## Current state (checked read-only on the dev database)
0 course-scoped grants and 0 `course_instructors` rows, so it would change nothing there. Other
institutions/environments must be inspected before applying.

## Review checklist
1. Run `inspect_course_instructor_grants.sql` (read-only) in every environment; query 2 lists what would
   convert, query 3 what is deliberately left alone, query 5 instructors the new rules would refuse.
2. Confirm query 2 matches expectations. Faculty grants without a `course_instructors` row are never touched.
3. Take a database backup.
4. Copy the file to `alembic/versions/0011b_course_instructor_grants.py` (revision `0011b`,
   `down_revision = "0011a"`; the next migration, Sprint 1C, then revises `0011b`).
5. Apply with the normal start-up (`alembic upgrade head`); it is one transaction and aborts, changing
   nothing, if any replacement grant is missing.
6. Clear the cached permissions of affected users (restart Redis or wait for the cache entry to expire),
   then check one instructor can still open their course builder and still cannot reach other courses.

## Rollback
`alembic downgrade 0011a` converts instructor-row grants back to `faculty` (same safety abort).

## Until it is applied
Old assignments keep working exactly as before (they hold `faculty` on the course). The instructor
endpoints handle both shapes: new assignments grant `course_instructor`; removing an instructor revokes
either grant.
