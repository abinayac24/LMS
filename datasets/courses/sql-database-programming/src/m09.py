from h import C, L, M, Q, S, links

L1 = L("Subqueries: Scalar, Correlated, EXISTS and LATERAL", 50, r"""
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
""", code=[
    C("EXISTS anti-join, scalar comparison and LATERAL top-N per group", r"""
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
""", output=r"""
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
""", explain=r"""
- `NOT EXISTS` finds `Cara` safely even if `orders` had `NULL` customer IDs.
- `LEFT JOIN LATERAL` keeps `Cara` (`NULL` order) while picking the top 2 orders (`200`, `120`) for `Asha`.
"""),
], links=links("subqueries"))

L2 = L("Views and Materialized Views", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- encapsulate reusable `SELECT` logic behind standard views (`CREATE OR REPLACE VIEW`),
- control access to sensitive columns by exposing narrow views instead of base tables,
- decide when to cache expensive aggregations with `CREATE MATERIALIZED VIEW` and `REFRESH MATERIALIZED VIEW`.

## Standard views vs materialized views

A **view** is a saved named query — it stores **no data of its own** and always reflects live changes in the underlying tables. Simple single-table views (without `GROUP BY`, `DISTINCT`, or `LIMIT`) are even automatically updatable in PostgreSQL!

A **materialized view** (supported natively in PostgreSQL) executes its query and **stores the result physically on disk** like a snapshot table so dashboards read it in milliseconds. You can even create indexes on a materialized view! Because its snapshot becomes stale as base tables change, refresh it explicitly with `REFRESH MATERIALIZED VIEW mv_name;` (or `REFRESH MATERIALIZED VIEW CONCURRENTLY mv_name;` when it has a unique index so readers aren't blocked).

## Real-world application and common mistakes

Analytics portals expose `v_monthly_revenue` views so reporting tools never duplicate complex multi-table joins, while HR views hide `salary_cents` columns from general staff. Never stack views 5 levels deep (`v5 -> v4 -> v3 -> v2 -> v1`) — nested views hide join explosions and hurt query planner clarity! Note also that in PostgreSQL 15+, setting `WITH (security_invoker = true)` on a view ensures row-level security and permissions are checked using the *calling user*'s privileges rather than the view creator's. When using `CREATE OR REPLACE VIEW`, remember you can add new columns at the end, yet cannot remove or rename existing columns without dropping and recreating the view.
""", code=[
    C("Creating a live view and a refreshable materialized view", r"""
CREATE TABLE invoices (
    inv_id  integer PRIMARY KEY,
    client  text    NOT NULL,
    cents   integer NOT NULL,
    paid    boolean NOT NULL
);

INSERT INTO invoices VALUES (1, 'Acme', 5000, true), (2, 'Acme', 3000, false), (3, 'Beta', 9000, true);

CREATE VIEW v_open_invoices AS
SELECT inv_id, client, cents
FROM invoices
WHERE paid = false;

CREATE MATERIALIZED VIEW mv_client_paid AS
SELECT client, SUM(cents) AS paid_cents
FROM invoices
WHERE paid = true
GROUP BY client;

-- Insert a new paid invoice: live view updates immediately, matview needs REFRESH
INSERT INTO invoices VALUES (4, 'Beta', 1500, true), (5, 'Gamma', 2200, false);

SELECT inv_id, client, cents FROM v_open_invoices ORDER BY inv_id;
SELECT client, paid_cents FROM mv_client_paid ORDER BY client;

REFRESH MATERIALIZED VIEW mv_client_paid;
SELECT client, paid_cents FROM mv_client_paid ORDER BY client;
""", output=r"""
 inv_id | client | cents 
--------+--------+-------
      2 | Acme   |  3000
      5 | Gamma  |  2200
(2 rows)

 client | paid_cents 
--------+------------
 Acme   |       5000
 Beta   |       9000
(2 rows)

 client | paid_cents 
--------+------------
 Acme   |       5000
 Beta   |      10500
(2 rows)
""", explain=r"""
- `v_open_invoices` immediately includes new unpaid invoice `5` (`Gamma`).
- `mv_client_paid` stays at `Beta: 9000` until `REFRESH MATERIALIZED VIEW` updates it to `10500`.
"""),
], links=links("views", "matviews"))

PRACTICE = L("Practice: Subqueries and Views", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- replace error-prone `NOT IN` subqueries with `NOT EXISTS`,
- write correlated `LATERAL` queries and clean reporting views,
- spot scalar-subquery multi-row errors and stale materialized views.

## Exercise 1 (beginner): Above-category average

List products whose price exceeds the average price of *their own* category using a correlated subquery.

## Exercise 2 (intermediate): Safe `NOT EXISTS` vs `NOT IN`

Create `employees (id, dept_id nullable)` and `departments (id)` and find departments with zero employees using `NOT EXISTS`.

## Exercise 3 (intermediate): `CREATE VIEW` security projection

Create a `v_public_profiles` view exposing `user_id`, `display_name`, and `joined_year` while hiding `email` and `password_hash`.

## Exercise 4 (debugging): Scalar subquery returning multiple rows

```sql
SELECT name, (SELECT order_id FROM orders o WHERE o.cid = c.cid) -- BUG if customer has >= 2 orders!
FROM customers c;
```

A scalar subquery in `SELECT` fails at runtime (`ERROR: more than one row returned by a subquery used as an expression`) as soon as a customer places a second order! Add `ORDER BY ... LIMIT 1` (or use `LATERAL` / `STRING_AGG`).

## Exercise 5 (advanced): Real-world scenario, latest order per customer via LATERAL

Use `LEFT JOIN LATERAL` to show each customer alongside their single most recent order date and amount.

## Self-check challenge

Update Exercise 5 to fetch the **top 2** most recent orders per customer by changing `LIMIT 1` to `LIMIT 2`, and verify that customers with zero orders still appear once with `NULL` order fields. Compare `EXPLAIN` output of `EXISTS` vs `IN` on a nullable foreign key column to observe how PostgreSQL optimizes semi-joins cleanly without falling into the three-valued `NULL` trap.
""", code=[
    C("Solutions 1, 3 & 5: correlated average, safe view and LATERAL latest order", r"""
CREATE TABLE items (item_id integer PRIMARY KEY, cat text NOT NULL, price integer NOT NULL);
INSERT INTO items VALUES (1, 'A', 100), (2, 'A', 200), (3, 'B', 50), (4, 'B', 70);

-- Ex1: above own-category average
SELECT i.item_id, i.cat, i.price
FROM items i
WHERE i.price > (SELECT AVG(i2.price) FROM items i2 WHERE i2.cat = i.cat)
ORDER BY i.item_id;

-- Ex3: restricted public view
CREATE TABLE users (user_id integer PRIMARY KEY, display_name text, email text, password_hash text);
INSERT INTO users VALUES (1, 'Asha', 'asha@x.test', 'hash123');
CREATE VIEW v_public_profiles AS SELECT user_id, display_name FROM users;
SELECT user_id, display_name FROM v_public_profiles;

-- Ex5: latest order per customer
CREATE TABLE buyers (bid integer PRIMARY KEY, name text NOT NULL);
CREATE TABLE purchases (pid integer PRIMARY KEY, bid integer REFERENCES buyers (bid), day date, total integer);
INSERT INTO buyers VALUES (1, 'Asha'), (2, 'Bilal');
INSERT INTO purchases VALUES (10, 1, DATE '2026-12-01', 40), (11, 1, DATE '2026-12-05', 75);

SELECT b.name, lat.day AS last_order_day, lat.total
FROM buyers b
LEFT JOIN LATERAL (
    SELECT p.day, p.total FROM purchases p WHERE p.bid = b.bid ORDER BY p.day DESC, p.pid DESC LIMIT 1
) lat ON true
ORDER BY b.bid;
""", output=r"""
 item_id | cat | price 
---------+-----+-------
       2 | A   |   200
       4 | B   |    70
(2 rows)

 user_id | display_name 
---------+--------------
       1 | Asha
(1 row)

 name  | last_order_day | total 
-------+----------------+-------
 Asha  | 2026-12-05     |    75
 Bilal |                |      
(2 rows)
""", explain=r"""
- Item `2` (`200 > 150`) and item `4` (`70 > 60`) beat their own category averages.
- `LEFT JOIN LATERAL` returns `Asha`'s `2026-12-05` purchase and `Bilal` with `NULL` fields.
"""),
])

QUIZ = L("Quiz: Subqueries, Views and Materialized Views", 20, r"""
## Learning objectives

- test your understanding of scalar/correlated subqueries, `EXISTS`, `LATERAL`, views, and materialized views.

Answer every question before checking the answer key below.
""", quiz=[
    Q("mcq", "Why is `NOT EXISTS` generally safer than `NOT IN (SELECT col FROM ...)`?", 1,
      "If the subquery returns even one `NULL`, `NOT IN` evaluates to `UNKNOWN` for every row and returns zero rows; `NOT EXISTS` handles `NULL` cleanly.",
      options=["NOT EXISTS skips indexes", "NOT IN returns 0 rows if any NULL appears in the subquery result", "NOT EXISTS removes duplicates automatically", "NOT IN is PostgreSQL-only"]),
    Q("mcq", "What happens when a scalar subquery inside a `SELECT` list returns 2 rows for an outer row?", 2,
      "PostgreSQL raises an error: `more than one row returned by a subquery used as an expression`.",
      options=["It picks the first row", "It returns NULL", "PostgreSQL raises a runtime error", "It duplicates the outer row"]),
    Q("truefalse", "A standard SQL `VIEW` automatically stores a cached copy of its rows on disk.", False,
      "A standard view stores only the query definition; a `MATERIALIZED VIEW` stores cached query results on disk."),
    Q("fill", "Which join keyword allows a `FROM`-clause subquery to reference columns from preceding tables on the same `FROM` list?", "LATERAL",
      "`LEFT JOIN LATERAL (...)` evaluates the subquery per outer row cleanly."),
    Q("debug", "After inserting new rows into the base table, why does `SELECT * FROM mv_sales;` still show yesterday's totals?",
      "Materialized views store a static snapshot until you run `REFRESH MATERIALIZED VIEW mv_sales;`.",
      "Standard views reflect live rows; materialized views must be refreshed explicitly."),
    Q("mcq", "Which clause lets `REFRESH MATERIALIZED VIEW CONCURRENTLY mv` run without blocking concurrent `SELECT` queries?", 0,
      "PostgreSQL requires at least one `UNIQUE` index on the materialized view to compute concurrent diffs.",
      options=["A UNIQUE index on the materialized view", "A CHECK constraint", "A foreign key", "A regular non-unique B-tree index"]),
    Q("short", "How do views help enforce the principle of least privilege?",
      "A view can project only non-sensitive columns or tenant-filtered rows so reporting roles read the view without receiving `SELECT` access to sensitive base columns.",
      "PostgreSQL executes views with the view owner's permissions by default (or `security_invoker` when configured)."),
])

ASSIGN = L("Assignment: Customer Cohort Subqueries & Reporting Views", 55, r"""
## Learning objectives

- combine `EXISTS`, scalar/correlated subqueries, `LATERAL` top-N queries, views, and materialized views in one clean analytics script,
- verify live view updates vs materialized view snapshots after inserting fresh rows,
- keep every query deterministic with explicit `ORDER BY`.

## Design notes and edge cases

Build `customers` and `orders`, create a live view `v_customer_summary` showing order count and lifetime spend (including `0` for customers with zero orders), a materialized view `mv_top_spenders`, and a `LATERAL` query returning each customer's latest order. Insert one new order after creating both views and query both to prove live vs materialized refresh behaviour.
""", assignment={
    "title": "Cohort subqueries and reporting views",
    "brief": "Write a PostgreSQL 16 script using `NOT EXISTS`, `LATERAL`, a standard view, and a materialized view with `REFRESH` over `customers` and `orders`.",
    "requirements": [
        "Create `customers` and `orders` and seed at least 4 customers (1 with 0 orders) and 5 orders.",
        "Write an `EXISTS` / `NOT EXISTS` query listing customers with zero orders.",
        "Write a `LEFT JOIN LATERAL` query showing each customer's single highest-amount order.",
        "Create `v_customer_summary` (standard view) and `mv_category_totals` (materialized view).",
        "Insert a new order, query both views before and after `REFRESH MATERIALIZED VIEW`, and display deterministic `ORDER BY` results.",
    ],
    "rubric": [("NOT EXISTS & LATERAL queries", 30), ("Standard view accuracy", 20),
               ("Materialized view & REFRESH lifecycle", 25), ("Seed data & zero-order handling", 15),
               ("Clean formatting & ORDER BY", 10)],
    "hints": ["Use `COALESCE(SUM(o.amount_cents), 0)` in `v_customer_summary` with `LEFT JOIN`."],
    "solution": C("Subqueries and views reference solution", r"""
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
""", output=r"""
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
""", explain=r"""
- After inserting order `6` (`Dev`, `'Books'`, `4000`), `v_customer_summary` reflects `Dev: 1 order, 4000` immediately, while `mv_category_totals` updates `'Books'` from `5700` to `9700` only after `REFRESH MATERIALIZED VIEW`.
"""),
})

MODULE = M("Subqueries, Views and Materialized Views", "Scalar, correlated, EXISTS and LATERAL subqueries, standard views and refreshable materialized views.", [
    S("Concepts", "Subqueries, views and materialized views.", [L1, L2]),
    S("Practice", "Exercises on subqueries and views.", [PRACTICE]),
    S("Assessment", "Quiz and assignment for module 9.", [QUIZ, ASSIGN]),
])
