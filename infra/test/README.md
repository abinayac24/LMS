# Worker end-to-end verification (runbook)

`run-worker-e2e.sh` proves that Dataset Setup and content import work through a REAL ARQ worker, and that the worker
re-checks governance (revocation) right before importing. The five tests live in
`backend/tests/integration/test_dataset_worker_e2e.py` (2) and `test_lms_import_worker_e2e.py` (3). In a plain `pytest`
run they are skipped by design (`IMPORT_E2E_WORKER` is not set).

## Prerequisites
* Docker with Compose v2, a bash shell (Linux/macOS, or Git Bash on Windows), and the project images built
  (`docker compose build backend`).
* The compose Postgres. The script starts it if needed (`docker compose up -d --wait postgres`). The isolated database
  `lms_test` lives on it and is created by `infra/postgres/init/01-roles.sql` on first volume creation (an older volume
  needs that database created by hand). The test suite rebuilds `lms_test` from the migrations and refuses any other name.
* Outbound network is NOT needed for the tests (`redis:7-alpine` must already be pulled or pullable).

## Invocation
```
bash infra/test/run-worker-e2e.sh              # the five tests
bash infra/test/run-worker-e2e.sh -k revoc     # extra arguments go to pytest
```
Exit code = pytest's exit code (0 = all five passed). About 80 s plus start-up.

## Environment (set by the script, nothing for you to export)
| Variable | Value | Where |
|---|---|---|
| `DATABASE_URL` / `MIGRATION_DATABASE_URL` | `lms_app` / `lms_owner` on database `lms_test` | worker and pytest container |
| `REDIS_URL` | the dedicated Redis container, db 15 | worker and pytest container |
| `STORAGE_LOCAL_ROOT` | `/tmp/lms-test-storage`, backed by a dedicated named volume | worker and pytest container |
| `IMPORT_E2E_WORKER=1`, `RUN_DB_TESTS=1` | set ONLY here | pytest container only (never the worker, the live backend or your shell) |
| `SMTP_HOST` | empty | no mail is ever sent |

## Safety properties
* The worker is the project image running `arq app.workers.settings.WorkerSettings` (the same functions and crons as production).
* It idles until the revocation test writes `revoked.marker`, so that test proves a job queued BEFORE a revocation is refused.
* After starting the worker the script reads the worker's effective `DATABASE_URL` and `REDIS_URL` and aborts with exit 90/91
  unless they are `lms_test` and the dedicated Redis. It never uses the live `lms` database, the compose `redis` service or the `lms_files` volume.
* Everything it creates carries the label `com.agnohire.lms-e2e=<run id>` and a name containing the run id.

## Failure handling and cleanup
* On ANY exit (success, test failure, Ctrl-C, error) the script removes exactly the containers with this run's label and
  this run's volume. Nothing else is touched. Check afterwards: `docker ps -a --filter label=com.agnohire.lms-e2e` and
  `docker volume ls | grep lms-e2e` should print nothing.
* If the host dies mid-run, leftovers are identifiable by the label and name prefix `lms-e2e-`; remove those by name only.
* A failing test prints its traceback in the pytest output; the worker log is gone with the container, so rerun with `-x`
  and add `docker logs` calls to the script if you need it while debugging.

## CI status
The repository contains no CI configuration (no `.github/`, no pipeline files), so nothing is wired in. The script needs only
Docker, the compose file and the built image, so it can be called as a single CI step on any provider once one is chosen.
