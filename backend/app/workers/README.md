# workers

A small Redis job queue and one worker process (ADR-0034). Arq (ADR-0005) was not adopted: its
`redis<6` pin conflicts with the project's redis 8.x and it needs the compiled hiredis extra.

- `queue.py`: enqueue, reliable fetch (BLMOVE), delayed retry, dead list.
- `jobs.py`: `@tenant_job`, which refuses a job whose organization/workspace context is invalid.
- `email_jobs.py`: the invitation email job (re-reads the database, derives the token).
- `runner.py`: `python -m app.workers.runner` (compose service `worker`, profile `app`).
