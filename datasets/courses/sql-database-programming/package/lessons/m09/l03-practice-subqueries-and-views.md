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

#### Example: Solutions 1, 3 & 5: correlated average, safe view and LATERAL latest order

```sql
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
```

Expected output:

```text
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
```

- Item `2` (`200 > 150`) and item `4` (`70 > 60`) beat their own category averages.
- `LEFT JOIN LATERAL` returns `Asha`'s `2026-12-05` purchase and `Bilal` with `NULL` fields.
