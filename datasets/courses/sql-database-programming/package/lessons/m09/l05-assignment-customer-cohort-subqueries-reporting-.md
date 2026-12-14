## Learning objectives

- combine `EXISTS`, scalar/correlated subqueries, `LATERAL` top-N queries, views, and materialized views in one clean analytics script,
- verify live view updates vs materialized view snapshots after inserting fresh rows,
- keep every query deterministic with explicit `ORDER BY`.

## Design notes and edge cases

Build `customers` and `orders`, create a live view `v_customer_summary` showing order count and lifetime spend (including `0` for customers with zero orders), a materialized view `mv_top_spenders`, and a `LATERAL` query returning each customer's latest order. Insert one new order after creating both views and query both to prove live vs materialized refresh behaviour.

## Assignment: Cohort subqueries and reporting views

Write a PostgreSQL 16 script using `NOT EXISTS`, `LATERAL`, a standard view, and a materialized view with `REFRESH` over `customers` and `orders`.

### Requirements

1. Create `customers` and `orders` and seed at least 4 customers (1 with 0 orders) and 5 orders.
2. Write an `EXISTS` / `NOT EXISTS` query listing customers with zero orders.
3. Write a `LEFT JOIN LATERAL` query showing each customer's single highest-amount order.
4. Create `v_customer_summary` (standard view) and `mv_category_totals` (materialized view).
5. Insert a new order, query both views before and after `REFRESH MATERIALIZED VIEW`, and display deterministic `ORDER BY` results.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| NOT EXISTS & LATERAL queries | 30 |
| Standard view accuracy | 20 |
| Materialized view & REFRESH lifecycle | 25 |
| Seed data & zero-order handling | 15 |
| Clean formatting & ORDER BY | 10 |

### Hints

- Use `COALESCE(SUM(o.amount_cents), 0)` in `v_customer_summary` with `LEFT JOIN`.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Subqueries and views reference solution

```sql
CREATE TABLE customers (cid integer PRIMARY KEY, name text NOT NULL);
CREATE TABLE orders (
    oid          integer PRIMARY KEY,
    cid          integer NOT NULL REFERENCES customers (cid),
    category     text    NOT NULL,
    amount_cents integer NOT NULL
);

INSERT INTO customers VALUES (1, 'Asha'), (2, 'Bilal'), (3, 'Cara'), (4, 'Dev');
INSERT INTO orders VALUES
    (1, 1, 'Books', 3500),
    (2, 1, 'Tech', 12000),
    (3, 2, 'Books', 2200),
    (4, 3, 'Tech', 8000),
    (5, 3, 'Tech', 9500);

-- Customers with zero orders
SELECT cid, name FROM customers c
WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.cid = c.cid)
ORDER BY cid;

-- Highest single order per customer via LATERAL
SELECT c.name, top.oid, top.amount_cents
FROM customers c
LEFT JOIN LATERAL (
    SELECT o.oid, o.amount_cents FROM orders o WHERE o.cid = c.cid ORDER BY o.amount_cents DESC, o.oid LIMIT 1
) top ON true
ORDER BY c.cid;

CREATE VIEW v_customer_summary AS
SELECT c.cid, c.name, COUNT(o.oid) AS order_count, COALESCE(SUM(o.amount_cents), 0) AS spend_cents
FROM customers c
LEFT JOIN orders o ON o.cid = c.cid
GROUP BY c.cid, c.name;

CREATE MATERIALIZED VIEW mv_category_totals AS
SELECT category, SUM(amount_cents) AS total_cents
FROM orders
GROUP BY category;

INSERT INTO orders VALUES (6, 4, 'Books', 4000);

SELECT cid, name, order_count, spend_cents FROM v_customer_summary ORDER BY cid;
SELECT category, total_cents FROM mv_category_totals ORDER BY category;
REFRESH MATERIALIZED VIEW mv_category_totals;
SELECT category, total_cents FROM mv_category_totals ORDER BY category;
```

Expected output:

```text
 cid | name 
-----+------
   4 | Dev
(1 row)

 name  | oid | amount_cents 
-------+-----+--------------
 Asha  |   2 |        12000
 Bilal |   3 |         2200
 Cara  |   5 |         9500
 Dev   |     |             
(4 rows)

 cid | name  | order_count | spend_cents 
-----+-------+-------------+-------------
   1 | Asha  |           2 |       15500
   2 | Bilal |           1 |        2200
   3 | Cara  |           2 |       17500
   4 | Dev   |           1 |        4000
(4 rows)

 category | total_cents 
----------+-------------
 Books    |        5700
 Tech     |       29500
(2 rows)

 category | total_cents 
----------+-------------
 Books    |        9700
 Tech     |       29500
(2 rows)
```

- After inserting order `6` (`Dev`, `'Books'`, `4000`), `v_customer_summary` reflects `Dev: 1 order, 4000` immediately, while `mv_category_totals` updates `'Books'` from `5700` to `9700` only after `REFRESH MATERIALIZED VIEW`.
