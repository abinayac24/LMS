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

#### Example: Composite, expression, and GIN indexes with EXPLAIN

```sql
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
```

Expected output:

```text
 event_id |       email        
----------+--------------------
       42 | User42@Example.COM
(1 row)

 urgent_count 
--------------
          500
(1 row)
```

- `ANALYZE events` updates table statistics so PostgreSQL's planner picks the optimal index plan.
- `lower(email)` uses `idx_events_email_lower`, and array containment `@>` uses `idx_events_tags_gin`.
