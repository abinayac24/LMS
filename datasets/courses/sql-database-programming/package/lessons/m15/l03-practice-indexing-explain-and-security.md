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

#### Example: Solutions 2, 3, 4 & 5: partial/GIN indexes, EXPLAIN check and safe dynamic SQL

```sql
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
```

Expected output:

```text
 pending_orders 
----------------
             60
(1 row)

 express_orders 
----------------
            120
(1 row)
```

- `idx_orders_pending` indexes only the 2% `'pending'` rows (`60` rows out of `3000`), keeping the index tiny and fast.
- `format('... %I ...', p_tbl)` with `USING p_status` eliminates SQL injection in dynamic PL/pgSQL.
