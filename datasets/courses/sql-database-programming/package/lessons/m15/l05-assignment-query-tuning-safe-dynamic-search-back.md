## Learning objectives

- design targeted B-tree, partial, and GIN indexes over a 5,000-row dataset,
- verify planner index adoption with `EXPLAIN (COSTS OFF)` and `ANALYZE`,
- write an injection-safe parameterized lookup function and summarize a `pg_dump` backup strategy.

## Design notes and edge cases

Seed a 5,000-row `audit_logs (log_id, tenant_id, severity, created_at, tags text[], payload jsonb)` table. Create: (1) a composite index `(tenant_id, created_at)` for per-tenant time-range queries, (2) a partial index `(created_at) WHERE severity = 'ERROR'` for fast incident triage, and (3) a GIN index on `payload`. Write a `count_tenant_errors(p_tenant_id, p_since)` function and verify `EXPLAIN (COSTS OFF)` uses an index scan rather than `Seq Scan`!

## Assignment: Indexed audit log tuning & safe search

Seed 5,000 `audit_logs` rows in PostgreSQL 16, create composite, partial, and GIN indexes, run `ANALYZE`, and verify index plans and parameterized queries.

### Requirements

1. Create `audit_logs` and populate 5,000 deterministic rows using `generate_series(1, 5000)`.
2. Create composite index `(tenant_id, created_at)`, partial index `(created_at) WHERE severity = 'ERROR'`, and GIN index on `payload`.
3. Run `ANALYZE audit_logs;` and verify an `Index` / `Bitmap` scan plan using `EXPLAIN (COSTS OFF)` on a selective query.
4. Create a parameterized SQL/PLpgSQL function `recent_tenant_errors(p_tenant integer, p_since date)` and a `PREPARE` / `EXECUTE` query safely binding parameters.
5. Print deterministic summary counts sorted cleanly.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| 5,000-row deterministic dataset | 15 |
| Composite, partial & GIN indexes | 30 |
| EXPLAIN plan verification | 20 |
| Injection-safe parameterized query & function | 25 |
| Clean output & comments | 10 |

### Hints

- Remember to call `ANALYZE audit_logs;` right after bulk-inserting and creating indexes so the planner has fresh row estimates.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Indexing & security reference solution

```sql
CREATE TABLE audit_logs (
    log_id     integer PRIMARY KEY,
    tenant_id  integer NOT NULL,
    severity   text    NOT NULL CHECK (severity IN ('INFO', 'WARN', 'ERROR')),
    created_at date    NOT NULL,
    payload    jsonb   NOT NULL
);

INSERT INTO audit_logs
SELECT g,
       1 + (g % 20),
       CASE WHEN g % 40 = 0 THEN 'ERROR' WHEN g % 10 = 0 THEN 'WARN' ELSE 'INFO' END,
       DATE '2026-01-01' + (g % 180),
       CASE WHEN g % 50 = 0 THEN '{"code": 503}'::jsonb ELSE '{"code": 200}'::jsonb END
FROM generate_series(1, 5000) AS g;

CREATE INDEX idx_logs_tenant_date ON audit_logs (tenant_id, created_at);
CREATE INDEX idx_logs_errors_date ON audit_logs (created_at) WHERE severity = 'ERROR';
CREATE INDEX idx_logs_payload_gin ON audit_logs USING gin (payload);
ANALYZE audit_logs;

CREATE FUNCTION recent_tenant_errors(p_tenant integer, p_since date)
RETURNS bigint LANGUAGE sql STABLE AS $$
    SELECT COUNT(*)
    FROM audit_logs
    WHERE tenant_id = p_tenant
      AND severity = 'ERROR'
      AND created_at >= p_since;
$$;

PREPARE find_by_code (jsonb) AS
    SELECT COUNT(*) AS matched FROM audit_logs WHERE payload @> $1;

SELECT recent_tenant_errors(1, DATE '2026-05-01') AS tenant1_errors;
EXECUTE find_by_code('{"code": 503}'::jsonb);
DEALLOCATE find_by_code;

-- Verify planner uses partial/index scan (non-Seq Scan) on selective ERROR query
EXPLAIN (COSTS OFF)
SELECT log_id, tenant_id FROM audit_logs WHERE severity = 'ERROR' AND created_at >= DATE '2026-06-01';
```

Expected output:

```text
 tenant1_errors 
----------------
             42
(1 row)

 matched 
---------
     100
(1 row)

                                     QUERY PLAN                                      
-------------------------------------------------------------------------------------
 Bitmap Heap Scan on audit_logs
   Recheck Cond: ((created_at >= '2026-06-01'::date) AND (severity = 'ERROR'::text))
   ->  Bitmap Index Scan on idx_logs_errors_date
         Index Cond: (created_at >= '2026-06-01'::date)
(4 rows)
```

- `EXPLAIN (COSTS OFF)` confirms PostgreSQL picks `idx_logs_errors_date` (`Bitmap Index Scan` / `Index Scan`) instead of scanning all 5,000 rows.
