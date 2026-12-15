## Learning objectives

By the end of this practice lesson you will be able to:

- write `LEFT JOIN` anti-joins, self-joins, and multi-table joins accurately,
- avoid join fan-out inflation when aggregating across multiple 1-to-many tables,
- compare datasets using `INTERSECT` and `EXCEPT`.

## Exercise 1 (beginner): Customers with zero orders (anti-join)

Use `LEFT JOIN orders ... WHERE o.order_id IS NULL` to list customers who have never placed an order.

## Exercise 2 (intermediate): Safe aggregation across two child tables

Given `users`, `posts`, and `likes`, explain why joining both at once inflates `COUNT(posts)` and compute exact `post_count` and `like_count` per user by pre-aggregating first.

## Exercise 3 (intermediate): Org chart 2-level hierarchy

Self-join `employees` twice (`e`, `mgr`, `director`) to show each employee, their direct manager, and their manager's manager.

## Exercise 4 (debugging): Filtering right table in WHERE

```sql
SELECT p.name, s.qty
FROM products p
LEFT JOIN stock s ON s.product_id = p.product_id
WHERE s.warehouse = 'East'; -- BUG: drops products not in East warehouse!
```

Move `AND s.warehouse = 'East'` into the `ON` clause so products with zero stock in `'East'` still appear with `NULL`.

## Exercise 5 (advanced): Real-world scenario, catalog drift audit

Use `EXCEPT` in a combined diff query (`'missing_in_prod'` vs `'extra_in_prod'`) via `UNION ALL` to compare staging SKUs against production SKUs.

## Self-check challenge

Extend Exercise 2's pre-aggregated CTE approach by adding a third `comments` child table and verifying that `post_count`, `like_count`, and `comment_count` all remain exact for a user with `0` posts and `2` comments. Check also how `FULL OUTER JOIN` highlights unmatched rows on both sides simultaneously during reconciliation audits across two external feeds where either system may contain orphan records.

#### Example: Solutions 1, 3 & 5: anti-join, 2-level self-join and bidirectional EXCEPT diff

```sql
CREATE TABLE customers (cid integer PRIMARY KEY, name text NOT NULL);
CREATE TABLE orders (oid integer PRIMARY KEY, cid integer REFERENCES customers (cid));
INSERT INTO customers VALUES (1, 'Asha'), (2, 'Bilal'), (3, 'Cara');
INSERT INTO orders VALUES (100, 1), (101, 1);

-- Ex1: customers with zero orders
SELECT c.cid, c.name
FROM customers c
LEFT JOIN orders o ON o.cid = c.cid
WHERE o.oid IS NULL
ORDER BY c.cid;

-- Ex5: bidirectional catalog diff using EXCEPT + UNION ALL
CREATE TABLE staging_skus (sku text PRIMARY KEY);
CREATE TABLE prod_skus (sku text PRIMARY KEY);
INSERT INTO staging_skus VALUES ('A1'), ('B2'), ('C3');
INSERT INTO prod_skus VALUES ('A1'), ('C3'), ('D4');

(SELECT 'missing_in_prod' AS status, sku FROM (SELECT sku FROM staging_skus EXCEPT SELECT sku FROM prod_skus) m)
UNION ALL
(SELECT 'extra_in_prod' AS status, sku FROM (SELECT sku FROM prod_skus EXCEPT SELECT sku FROM staging_skus) e)
ORDER BY status, sku;
```

Expected output:

```text
 cid | name  
-----+-------
   2 | Bilal
   3 | Cara
(2 rows)

     status      | sku 
-----------------+-----
 extra_in_prod   | D4
 missing_in_prod | B2
(2 rows)
```

- The anti-join returns Bilal and Cara cleanly; the bidirectional `EXCEPT` diff identifies `'B2'` missing from prod and `'D4'` extra in prod.
