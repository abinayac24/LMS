## Learning objectives

By the end of this practice lesson you will be able to:

- audit SQL queries and migrations for `NULL`, `LEFT JOIN`, fan-out, and index-disabling bugs,
- refactor slow or unsafe SQL into clean, sargable, injection-safe PostgreSQL queries.

## Five-point SQL review checklist

1. **`NOT IN` with NULLs**: replace `WHERE id NOT IN (SELECT mgr_id FROM ...)` with `NOT EXISTS`.
2. **`LEFT JOIN` + `WHERE`**: move right-table predicates into `ON` so unmatched left rows survive.
3. **Parameter shadowing in PL/pgSQL**: prefix arguments (`p_email`) instead of matching column names.
4. **Non-sargable date filters**: rewrite `EXTRACT(YEAR FROM ts) = 2026` as `ts >= '2026-01-01' AND ts < '2027-01-01'`.
5. **Unordered pagination**: always end `ORDER BY` with a unique primary key before `LIMIT/OFFSET` or keyset comparison.

## Self-check refactoring drill

Inspect the fixed query below: instead of joining two independent child tables (`orders` and `tickets`) directly onto `customers` (which multiplies sums!), aggregate each child table inside its own CTE first, then `LEFT JOIN` both summaries onto `customers`. That pattern prevents Cartesian inflation regardless of how many rows either child holds.

## Self-check verification drill

Before starting the capstone, review these three questions: (1) Why does `COUNT(o.order_id)` return `0` for `Bilal` while `COUNT(*)` would return `1` on a `LEFT JOIN`? (2) Why does wrapping `WHERE` conditions with `COALESCE` around nullable columns block standard B-tree index seeks? (3) Why must every paginated `ORDER BY` end with a unique key tie-breaker? Confirm your answers against the refactored query below and verify that `Bilal` appears with `0` orders, `0` spend, and `0` support tickets cleanly.

#### Example: Fan-out-safe multi-child customer summary with CTEs

```sql
CREATE TABLE customers (cid integer PRIMARY KEY, name text NOT NULL);
CREATE TABLE orders (oid integer PRIMARY KEY, cid integer REFERENCES customers (cid), cents integer NOT NULL);
CREATE TABLE tickets (tid integer PRIMARY KEY, cid integer REFERENCES customers (cid));

INSERT INTO customers VALUES (1, 'Asha'), (2, 'Bilal');
INSERT INTO orders VALUES (10, 1, 500), (11, 1, 700);
INSERT INTO tickets VALUES (100, 1), (101, 1), (102, 1);

WITH ord_agg AS (
    SELECT cid, COUNT(*) AS order_cnt, SUM(cents) AS spend_cents FROM orders GROUP BY cid
),
tkt_agg AS (
    SELECT cid, COUNT(*) AS ticket_cnt FROM tickets GROUP BY cid
)
SELECT c.cid, c.name,
       COALESCE(o.order_cnt, 0) AS orders,
       COALESCE(o.spend_cents, 0) AS spend_cents,
       COALESCE(t.ticket_cnt, 0) AS tickets
FROM customers c
LEFT JOIN ord_agg o ON o.cid = c.cid
LEFT JOIN tkt_agg t ON t.cid = c.cid
ORDER BY c.cid;
```

Expected output:

```text
 cid | name  | orders | spend_cents | tickets 
-----+-------+--------+-------------+---------
   1 | Asha  |      2 |        1200 |       3
   2 | Bilal |      0 |           0 |       0
(2 rows)
```

- Asha has `2` orders (`1200` cents) and `3` tickets; pre-aggregating prevents multiplying `1200 x 3 = 3600`!
