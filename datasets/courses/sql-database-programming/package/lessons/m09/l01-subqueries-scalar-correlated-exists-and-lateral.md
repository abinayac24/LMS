## Learning objectives

By the end of this lesson you will be able to:

- write scalar, list (`IN` / `ANY`), and `FROM`-clause (derived table) subqueries,
- distinguish uncorrelated subqueries from **correlated** subqueries referencing outer columns,
- prefer `EXISTS` / `NOT EXISTS` over `IN` / `NOT IN` when `NULL` values may exist,
- use PostgreSQL `LATERAL` joins to compute top-N-per-group cleanly.

## Subqueries and `EXISTS` vs `IN`

A **scalar subquery** returns at most 1 row and 1 column (usable in `SELECT` or `WHERE price > (SELECT AVG(price) FROM products)`). If it ever returns > 1 row, PostgreSQL raises a runtime error!

For membership and anti-joins, **`EXISTS (SELECT 1 FROM ... WHERE ...)`** stops scanning as soon as it finds the first matching row and is **immune to the `NOT IN (..., NULL)` trap**: `NOT EXISTS` handles `NULL` foreign keys accurately without silently returning zero rows.

## Top-N per group with `CROSS JOIN LATERAL`

A `LATERAL` subquery can reference columns from tables listed earlier in `FROM` — like a correlated subquery that returns multiple columns or rows! Pairing `LEFT JOIN LATERAL (... ORDER BY ... LIMIT 2) top ON true` fetches the 2 latest orders per customer cleanly in a single query.

## Common mistakes

- Using `WHERE col NOT IN (SELECT nullable_col FROM ...)` — if a single row returns `NULL`, the entire query returns 0 rows! Use `NOT EXISTS` instead.
- Writing a scalar subquery in `SELECT` that runs once per outer row over huge tables when a `JOIN` against a pre-aggregated subquery would run in one hash pass.
- Forgetting `ON true` when writing `LEFT JOIN LATERAL (...) alias ON true` — without `ON true`, PostgreSQL treats a `LEFT JOIN` syntax as incomplete!

#### Example: EXISTS anti-join, scalar comparison and LATERAL top-N per group

```sql
CREATE TABLE customers (cid integer PRIMARY KEY, name text NOT NULL);
CREATE TABLE orders (oid integer PRIMARY KEY, cid integer REFERENCES customers (cid), amount integer NOT NULL);

INSERT INTO customers VALUES (1, 'Asha'), (2, 'Bilal'), (3, 'Cara');
INSERT INTO orders VALUES (10, 1, 50), (11, 1, 200), (12, 1, 120), (13, 2, 90);

-- Above-average orders
SELECT oid, cid, amount
FROM orders
WHERE amount > (SELECT AVG(amount) FROM orders)
ORDER BY oid;

-- Customers with zero orders via NOT EXISTS
SELECT c.cid, c.name
FROM customers c
WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.cid = c.cid)
ORDER BY c.cid;

-- Top 2 highest orders per customer via LEFT JOIN LATERAL
SELECT c.name, t.oid, t.amount
FROM customers c
LEFT JOIN LATERAL (
    SELECT o.oid, o.amount
    FROM orders o
    WHERE o.cid = c.cid
    ORDER BY o.amount DESC, o.oid
    LIMIT 2
) t ON true
ORDER BY c.cid, t.amount DESC NULLS LAST;
```

Expected output:

```text
 oid | cid | amount 
-----+-----+--------
  11 |   1 |    200
  12 |   1 |    120
(2 rows)

 cid | name 
-----+------
   3 | Cara
(1 row)

 name  | oid | amount 
-------+-----+--------
 Asha  |  11 |    200
 Asha  |  12 |    120
 Bilal |  13 |     90
 Cara  |     |       
(4 rows)
```

- `NOT EXISTS` finds `Cara` safely even if `orders` had `NULL` customer IDs.
- `LEFT JOIN LATERAL` keeps `Cara` (`NULL` order) while picking the top 2 orders (`200`, `120`) for `Asha`.
