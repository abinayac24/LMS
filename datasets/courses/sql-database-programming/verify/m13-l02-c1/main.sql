CREATE TABLE job_queue (
    job_id integer PRIMARY KEY,
    status text NOT NULL CHECK (status IN ('queued', 'running', 'done')),
    worker text
);

INSERT INTO job_queue VALUES (1, 'queued', NULL), (2, 'queued', NULL), (3, 'done', 'w0');

-- Claim the next queued job atomically using FOR UPDATE SKIP LOCKED
BEGIN;
WITH next_job AS (
    SELECT job_id
    FROM job_queue
    WHERE status = 'queued'
    ORDER BY job_id
    FOR UPDATE SKIP LOCKED
    LIMIT 1
)
UPDATE job_queue q
SET status = 'running', worker = 'worker-1'
FROM next_job
WHERE q.job_id = next_job.job_id
RETURNING q.job_id, q.status, q.worker;
COMMIT;

SELECT job_id, status, worker FROM job_queue ORDER BY job_id;
