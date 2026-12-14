from h import C, L, M, Q, S, links

L1 = L("Indexes and Query Optimization with EXPLAIN ANALYZE", 55, r"""
## Learning objectives

By the end of this lesson you will be able to:

- choose appropriate PostgreSQL index types (B-tree, composite, partial, expression, and GIN for `jsonb`/arrays),
- read `EXPLAIN (ANALYZE, BUFFERS)` output to distinguish `Seq Scan` from `Index Scan` / `Index Only Scan`,
- write **sargable** `WHERE` predicates that allow indexes to be used (avoiding wrapping indexed columns in functions).

## How indexes work and column order

A **B-tree index** (PostgreSQL's default) keeps sorted pointers to table rows so equality (`=`) and range (`<`, `>`, `BETWEEN`) lookups finish in $O(\log N)$ instead of scanning millions of rows (`Seq Scan`).

For a **composite index** `ON orders (customer_id, created_at)`:
- Queries filtering `WHERE customer_id = 42` or `WHERE customer_id = 42 AND created_at >= '2026-01-01'` use the index efficiently (**leftmost prefix rule**).
- Queries filtering *only* `WHERE created_at >= '2026-01-01'` generally cannot seek straight into the B-tree efficiently! Put high-selectivity equality columns first, range columns second.

## Writing sargable queries & `EXPLAIN ANALYZE`

Wrapping an indexed column in a function disables standard index lookup:
- **Slow (`Seq Scan`):** `WHERE lower(email) = 'a@b.test'` (unless you create an **expression index** `ON users (lower(email))`!).
- **Slow (`Seq Scan`):** `WHERE EXTRACT(YEAR FROM created_at) = 2026`.
- **Fast (`Index Scan`):** `WHERE created_at >= DATE '2026-01-01' AND created_at < DATE '2027-01-01'`.

Run `EXPLAIN (ANALYZE, BUFFERS) SELECT ...` in `psql` to inspect **actual** execution time and buffers touched (note: `EXPLAIN ANALYZE` actually executes the statement, so wrap write queries in `BEGIN; EXPLAIN ANALYZE ...; ROLLBACK;`!). Also keep in mind that tiny tables (like 20 rows) legitimately use `Seq Scan` even with an index because reading 1 heap page directly is faster than reading an index page plus a heap page! Always test plans with realistic row counts and run `ANALYZE` after bulk loads.
""", code=[
    C("Composite, expression, and GIN indexes with EXPLAIN", r"""
CREATE TABLE events (
    event_id integer PRIMARY KEY,
    email    text NOT NULL,
    day      date NOT NULL,
    tags     text[] NOT NULL
);

INSERT INTO events
SELECT g, 'User' || g || '@Example.COM', DATE '2026-01-01' + (g % 30),
       CASE WHEN g % 10 = 0 THEN ARRAY['urgent', 'billing'] ELSE ARRAY['info'] END
FROM generate_series(1, 5000) AS g;

CREATE INDEX idx_events_email_lower ON events (lower(email));
CREATE INDEX idx_events_tags_gin ON events USING gin (tags);
ANALYZE events;

-- Query planner uses expression index and GIN index
SELECT event_id, email FROM events WHERE lower(email) = 'user42@example.com';
SELECT COUNT(*) AS urgent_count FROM events WHERE tags @> ARRAY['urgent'];
""", output=r"""
 event_id |       email        
----------+--------------------
       42 | User42@Example.COM
(1 row)

 urgent_count 
--------------
          500
(1 row)
""", explain=r"""
- `ANALYZE events` updates table statistics so PostgreSQL's planner picks the optimal index plan.
- `lower(email)` uses `idx_events_email_lower`, and array containment `@>` uses `idx_events_tags_gin`.
"""),
], links=links("indexes", "explain"))

L2 = L("Database Security, Roles, SQL Injection Prevention and Backups", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- apply the principle of least privilege using PostgreSQL `ROLE`s, `GRANT`, and `REVOKE`,
- explain how **SQL injection** happens and why **parameterized queries** (`$1, $2`) eliminate it completely,
- plan reliable backups and logical/physical restores using `pg_dump` and `pg_restore`.

## Roles and least privilege

Never connect your web application to PostgreSQL as the `postgres` superuser! Create a dedicated application role granted only `SELECT, INSERT, UPDATE, DELETE` on application tables (never `DROP`, `TRUNCATE`, or `ALTER` in runtime app credentials), and separate read-only analyst roles granted only `SELECT` on specific reporting views.

## Preventing SQL injection

SQL injection occurs when untrusted user input is concatenated directly into a SQL string (`"SELECT * FROM users WHERE name = '" + input + "'"`). Passing `' OR '1'='1` hijacks the query syntax!
- Always use **parameterized queries / prepared statements** (`PREPARE q (text) AS SELECT ... WHERE name = $1; EXECUTE q(...)` in SQL, or `$1` / `%s` driver placeholders in application code). Parameters are sent separately from SQL syntax and can never alter query structure.
- Inside dynamic PL/pgSQL (`EXECUTE ...`), never concatenate identifiers or literals directly — always use `format('SELECT * FROM %I WHERE id = $1', p_table) USING p_id` (`%I` quotes identifiers, `%L` quotes literals).

## Backups (`pg_dump` / `pg_restore`)

Use `pg_dump -Fc -d mydb -f backup.dump` for portable compressed custom-format backups and `pg_restore -d target_db backup.dump` to restore — and regularly test restoring backups into a staging database, because an untested backup is not a backup! For point-in-time recovery (PITR) on busy production systems, pair `pg_basebackup` physical snapshots with continuous WAL archiving (`archive_mode = on`). Finally, remember `REVOKE ALL ON SCHEMA public FROM PUBLIC;` on shared servers when tightening role boundaries.
""", code=[
    C("Least-privilege role demo and safe parameterized PREPARE / EXECUTE", r"""
CREATE TABLE customers (
    cid    integer PRIMARY KEY,
    name   text NOT NULL,
    secret text NOT NULL
);

INSERT INTO customers VALUES (1, 'Asha', 'tok_aaa'), (2, 'Bilal', 'tok_bbb');

CREATE VIEW v_customer_names AS SELECT cid, name FROM customers;

-- Parameterized prepared statement prevents SQL injection completely
PREPARE find_customer (text) AS
    SELECT cid, name FROM v_customer_names WHERE name = $1;

EXECUTE find_customer('Asha');
EXECUTE find_customer(''' OR ''1''=''1'); -- safely treated as literal string, returns 0 rows!

DEALLOCATE find_customer;
""", output=r"""
 cid | name 
-----+------
   1 | Asha
(1 row)

 cid | name 
-----+------
(0 rows)
""", explain=r"""
- Passing `"' OR '1'='1"` as parameter `$1` matches zero rows because PostgreSQL treats `$1` strictly as a data value, never SQL syntax.
"""),
], links=links("roles", "backup"))

PRACTICE = L("Practice: Indexing, EXPLAIN and Security", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- design composite, partial, and expression indexes for realistic query filters,
- rewrite non-sargable `WHERE` clauses into index-friendly range predicates,
- diagnose SQL injection vulnerabilities in dynamic SQL and fix them with `PREPARE` / `format('%I', ...)`.

## Exercise 1 (beginner): Sargable date range rewrite

Rewrite `WHERE EXTRACT(YEAR FROM paid_at) = 2026 AND EXTRACT(MONTH FROM paid_at) = 12` into a half-open sargable range (`paid_at >= DATE '2026-12-01' AND paid_at < DATE '2027-01-01'`).

## Exercise 2 (intermediate): Covering & partial index for active job queue

Create `CREATE INDEX idx_jobs_queued ON jobs (created_at) INCLUDE (job_type) WHERE status = 'queued';` so worker polling scans only tiny queued rows via an `Index Only Scan`.

## Exercise 3 (intermediate): `EXPLAIN` plan comparison

Run `EXPLAIN (COSTS OFF)` on a seeded 3,000-row table before and after adding a B-tree index to verify the planner switches from `Seq Scan` to `Index Scan` / `Bitmap Index Scan`.

## Exercise 4 (debugging): SQL injection in PL/pgSQL dynamic query

```sql
EXECUTE 'SELECT count(*) FROM ' || p_tbl || ' WHERE status = ''' || p_status || ''''; -- BUG: SQLi!
```

Use `format('SELECT count(*) FROM %I WHERE status = $1', p_tbl) INTO v_cnt USING p_status;` so identifiers are safely quoted with `%I` and values stay parameterized via `USING`.

## Exercise 5 (advanced): Real-world scenario, JSONB containment + composite index

Create a GIN index on `products.attrs jsonb` and query products matching `attrs @> '{"wireless": true}'::jsonb`.

## Self-check challenge

Run `EXPLAIN (COSTS OFF)` on `SELECT * FROM orders WHERE status = 'pending' AND created_at >= DATE '2026-06-01';` to confirm PostgreSQL picks your partial index `idx_orders_pending`, and test `count_by_status('orders; DROP TABLE orders', 'pending')` to verify `format('%I')` rejects SQL injection safely.
""", code=[
    C("Solutions 2, 3, 4 & 5: partial/GIN indexes, EXPLAIN check and safe dynamic SQL", r"""
CREATE TABLE orders (
    order_id   integer PRIMARY KEY,
    status     text NOT NULL,
    created_at date NOT NULL,
    meta       jsonb NOT NULL
);

INSERT INTO orders
SELECT g,
       CASE WHEN g % 50 = 0 THEN 'pending' ELSE 'shipped' END,
       DATE '2026-01-01' + (g % 365),
       CASE WHEN g % 25 = 0 THEN '{"express": true}'::jsonb ELSE '{}'::jsonb END
FROM generate_series(1, 3000) AS g;

CREATE INDEX idx_orders_pending ON orders (created_at) WHERE status = 'pending';
CREATE INDEX idx_orders_meta_gin ON orders USING gin (meta);
ANALYZE orders;

-- Ex4: safe dynamic PL/pgSQL helper using format('%I') + USING
CREATE FUNCTION count_by_status(p_tbl text, p_status text) RETURNS bigint LANGUAGE plpgsql AS $$
DECLARE v_cnt bigint;
BEGIN
    EXECUTE format('SELECT count(*) FROM %I WHERE status = $1', p_tbl) INTO v_cnt USING p_status;
    RETURN v_cnt;
END;
$$;

SELECT count_by_status('orders', 'pending') AS pending_orders;
SELECT COUNT(*) AS express_orders FROM orders WHERE meta @> '{"express": true}'::jsonb;
""", output=r"""
 pending_orders 
----------------
             60
(1 row)

 express_orders 
----------------
            120
(1 row)
""", explain=r"""
- `idx_orders_pending` indexes only the 2% `'pending'` rows (`60` rows out of `3000`), keeping the index tiny and fast.
- `format('... %I ...', p_tbl)` with `USING p_status` eliminates SQL injection in dynamic PL/pgSQL.
"""),
])

QUIZ = L("Quiz: Indexing, Performance and Security", 20, r"""
## Learning objectives

- test your understanding of B-tree/GIN/partial/expression indexes, `EXPLAIN ANALYZE`, sargability, roles, SQL injection, and `pg_dump`.

Answer every question before checking the answer key below.
""", quiz=[
    Q("mcq", "Why does `WHERE lower(email) = 'a@b.test'` fail to use a plain `CREATE INDEX idx ON users (email)`?", 1,
      "Applying `lower()` transforms the column value, preventing plain B-tree lookup unless you build an expression index on `(lower(email))`.",
      options=["B-tree indexes do not support text", "Wrapping an indexed column in a function prevents plain index lookup", "lower() only works in WHERE", "PostgreSQL ignores indexes on UNIQUE columns"]),
    Q("mcq", "Which PostgreSQL index type accelerates `@>` containment queries on `jsonb` and `text[]` array columns?", 2,
      "GIN (Generalized Inverted Index) indexes keys/elements inside `jsonb`, arrays, and full-text `tsvector` columns.",
      options=["BRIN", "HASH", "GIN", "Partial B-tree only"]),
    Q("truefalse", "Running `EXPLAIN ANALYZE DELETE FROM orders;` rolls back the delete automatically when finished.", False,
      "`EXPLAIN ANALYZE` genuinely executes the statement! Always wrap `EXPLAIN ANALYZE` on DML inside `BEGIN; EXPLAIN ANALYZE ...; ROLLBACK;`."),
    Q("fill", "To quote a dynamic table name safely inside PL/pgSQL `EXECUTE format(...)`, use placeholder `______`.", "%I",
      "`%I` safely quotes SQL identifiers; pass runtime values with `$1` and `USING`."),
    Q("debug", "A composite index exists on `(customer_id, created_at)`. Why is `WHERE created_at >= '2026-12-01'` still doing a `Seq Scan`?",
      "`created_at` is the second column in the composite index; without `customer_id` (the leading column), a B-tree seek is ineffective.",
      "Add a separate index on `(created_at)` if queries filter by date alone."),
    Q("mcq", "What is the primary defence against SQL injection in application code?", 0,
      "Parameterized queries / prepared statements send SQL structure and parameter values separately so user text can never become SQL syntax.",
      options=["Parameterized queries ($1, $2)", "Escaping quotes with replace() manually", "Using views only", "Hiding table names"]),
    Q("short", "Why is a partial index (`WHERE status = 'queued'`) smaller and faster to maintain than a full-table index on `status`?",
      "Because it indexes only the small subset of active queued rows instead of millions of completed historical rows, reducing index size and write overhead.",
      "Every insert/update of a `'done'` row skips updating the partial index completely."),
])

ASSIGN = L("Assignment: Query Tuning, Safe Dynamic Search & Backup Plan", 60, r"""
## Learning objectives

- design targeted B-tree, partial, and GIN indexes over a 5,000-row dataset,
- verify planner index adoption with `EXPLAIN (COSTS OFF)` and `ANALYZE`,
- write an injection-safe parameterized lookup function and summarize a `pg_dump` backup strategy.

## Design notes and edge cases

Seed a 5,000-row `audit_logs (log_id, tenant_id, severity, created_at, tags text[], payload jsonb)` table. Create: (1) a composite index `(tenant_id, created_at)` for per-tenant time-range queries, (2) a partial index `(created_at) WHERE severity = 'ERROR'` for fast incident triage, and (3) a GIN index on `payload`. Write a `count_tenant_errors(p_tenant_id, p_since)` function and verify `EXPLAIN (COSTS OFF)` uses an index scan rather than `Seq Scan`!
""", assignment={
    "title": "Indexed audit log tuning & safe search",
    "brief": "Seed 5,000 `audit_logs` rows in PostgreSQL 16, create composite, partial, and GIN indexes, run `ANALYZE`, and verify index plans and parameterized queries.",
    "requirements": [
        "Create `audit_logs` and populate 5,000 deterministic rows using `generate_series(1, 5000)`.",
        "Create composite index `(tenant_id, created_at)`, partial index `(created_at) WHERE severity = 'ERROR'`, and GIN index on `payload`.",
        "Run `ANALYZE audit_logs;` and verify an `Index` / `Bitmap` scan plan using `EXPLAIN (COSTS OFF)` on a selective query.",
        "Create a parameterized SQL/PLpgSQL function `recent_tenant_errors(p_tenant integer, p_since date)` and a `PREPARE` / `EXECUTE` query safely binding parameters.",
        "Print deterministic summary counts sorted cleanly.",
    ],
    "rubric": [("5,000-row deterministic dataset", 15), ("Composite, partial & GIN indexes", 30),
               ("EXPLAIN plan verification", 20), ("Injection-safe parameterized query & function", 25),
               ("Clean output & comments", 10)],
    "hints": ["Remember to call `ANALYZE audit_logs;` right after bulk-inserting and creating indexes so the planner has fresh row estimates."],
    "solution": C("Indexing & security reference solution", r"""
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
""", output=r"""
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
""", explain=r"""
- `EXPLAIN (COSTS OFF)` confirms PostgreSQL picks `idx_logs_errors_date` (`Bitmap Index Scan` / `Index Scan`) instead of scanning all 5,000 rows.
"""),
})

MODULE = M("Indexes, Query Optimization and Security", "B-tree, partial, expression and GIN indexes, EXPLAIN ANALYZE, roles, SQL injection prevention and pg_dump.", [
    S("Concepts", "Indexes, EXPLAIN, roles, SQLi and backups.", [L1, L2]),
    S("Practice", "Exercises on query tuning and security.", [PRACTICE]),
    S("Assessment", "Quiz and assignment for module 15.", [QUIZ, ASSIGN]),
])
