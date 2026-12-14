## Learning objectives

By the end of this lesson you will be able to:

- explain how PostgreSQL **MVCC** (Multi-Version Concurrency Control) lets readers never block writers and writers never block readers,
- compare PostgreSQL's isolation levels (`READ COMMITTED`, `REPEATABLE READ`, `SERIALIZABLE`),
- prevent lost updates and race conditions using `SELECT ... FOR UPDATE`, `SKIP LOCKED`, and atomic single-statement updates.

## MVCC and isolation levels

Traditional lock-based databases force `SELECT` readers to wait behind `UPDATE` writers. PostgreSQL uses **MVCC**: updating a row writes a new row version so concurrent readers keep reading their consistent snapshot without blocking!

| Isolation level | Dirty reads? | Non-repeatable reads? | Phantom reads? | Serialization anomalies? |
|---|---|---|---|---|
| `READ COMMITTED` (PG default) | No | Possible | Possible | Possible |
| `REPEATABLE READ` | No | No | No (in PG!) | Possible (write skew) |
| `SERIALIZABLE` | No | No | No | Prevented (may raise serialization error -> retry!) |

## Preventing race conditions and deadlocks

When two sessions read `qty = 1` at the same time and both subtract `1`, a **lost update** oversells inventory! Fix it in one of two ways:
1. **Atomic conditional `UPDATE`**: `UPDATE inventory SET qty = qty - 1 WHERE sku = 'X' AND qty >= 1 RETURNING qty;` (PostgreSQL locks the matched row automatically during the update!).
2. **Explicit row lock**: `SELECT qty FROM inventory WHERE sku = 'X' FOR UPDATE;` inside `BEGIN ... COMMIT` (and `FOR UPDATE SKIP LOCKED` for concurrent job-queue workers!).

## Real-world application and common mistakes

To prevent **deadlocks** (Session A locks row 1 then waits for row 2 while Session B locks row 2 then waits for row 1), always lock multiple rows in a **consistent sorted order** (e.g., `WHERE id IN (1, 2) ORDER BY id FOR UPDATE`) and keep transactions short — never hold a DB transaction open while calling an external HTTP API!

#### Example: Atomic stock decrement and FOR UPDATE SKIP LOCKED job claim

```sql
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
```

Expected output:

```text
 job_id | status  |  worker  
--------+---------+----------
      1 | running | worker-1
(1 row)

 job_id | status  |  worker  
--------+---------+----------
      1 | running | worker-1
      2 | queued  | 
      3 | done    | w0
(3 rows)
```

- `FOR UPDATE SKIP LOCKED` lets multiple worker processes claim disjoint jobs concurrently without waiting on each other's row locks!
