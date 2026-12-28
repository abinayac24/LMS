# PostgreSQL object storage: operation and rollback

Applies to migration `0035_pg_object_storage` and `STORAGE_BACKEND=postgres` (default stays `local`).

## What is stored where
- `storage_objects` / `storage_object_chunks` (tenant tables, forced RLS) hold the bytes; the SAME `tenants/<id>/lms/...` keys that `content_files.storage_key` / `content_imports.storage_key` already hold. No other table changes.
- Backend and worker must use the same `STORAGE_BACKEND` (and the same database). Neither needs the disk volume when it is `postgres`.

## Checks before and after a switch
```
python -m app.scripts.copy_storage_to_postgres --root <disk root>            # dry run: disk -> PostgreSQL
python -m app.scripts.copy_storage_to_postgres --root <disk root> --apply    # copy + SHA-256 verify, idempotent
python -m app.scripts.copy_postgres_to_storage --root <disk root>            # dry run: PostgreSQL -> disk
python -m app.scripts.copy_postgres_to_storage --root <disk root> --apply    # rollback copy
```
Both tools: dry run by default, idempotent, SHA-256 verified, never overwrite (differences are reported as CONFLICT and
left alone), exit 1 on conflict/damage/failure.

## Rollback procedure (tested on a restored copy of LMS_v2)
1. Take a fresh `pg_dump -Fc` of the database and keep it.
2. Stop writers (or accept that files uploaded after step 3 exist only in PostgreSQL).
3. `copy_postgres_to_storage --root <disk root>` (dry run), read the report: DAMAGED lines name objects with a missing chunk
   or wrong hash (they are NOT written), CONFLICT lines name files that already exist with other content.
4. `copy_postgres_to_storage --root <disk root> --apply`; run it again: it must print `skipped_same=<all>`.
5. Set `STORAGE_BACKEND=local` (and `STORAGE_LOCAL_ROOT` to that root, mounted into backend AND worker) and restart both.
6. Spot-check: a student opens a lesson and downloads a file; compare with the recorded SHA-256.
7. Only when everything is confirmed: `alembic downgrade 0034` (drops the two storage tables; nothing else). Never
   delete the Docker/disk files before this point. Worst case restore the dump from step 1.

## Failure behaviour (verified)
- Missing object: `404 FILE_CONTENT_MISSING`; missing chunk inside the requested byte range or size mismatch:
  `503 FILE_CONTENT_DAMAGED`. Both are answered BEFORE any header is sent, never as a half-delivered body.
- Uploads are one transaction per object; a failed/oversized upload leaves the previous object and no chunk rows.
- A worker killed mid-import leaves the import `importing`; after the 30 min stale window (item 45 min) "Retry failed"
  discards the partial draft course and imports again (no duplicates, no orphan objects).
