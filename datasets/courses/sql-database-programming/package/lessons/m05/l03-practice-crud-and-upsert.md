## Learning objectives

By the end of this practice lesson you will be able to:

- write batch `INSERT ... SELECT` pipelines and idempotent `ON CONFLICT` sync queries,
- perform multi-table `UPDATE ... FROM` and `DELETE ... USING` operations safely,
- spot missing `WHERE` clauses and `ON CONFLICT` without unique indexes.

## Exercise 1 (beginner): INSERT from SELECT

Copy active `'vip'` customers from `raw_leads` into `customers` using `INSERT INTO ... SELECT ...`.

## Exercise 2 (intermediate): Daily metric counter upsert

Maintain `daily_hits (day date, path text, hits int, PRIMARY KEY (day, path))` and upsert hits for `'2026-12-10'` twice so counts accumulate accurately.

## Exercise 3 (intermediate): Archiving and deleting in one statement (PostgreSQL CTE)

Move cancelled orders into `archived_orders` using `WITH moved AS (DELETE FROM orders WHERE status = 'cancelled' RETURNING *) INSERT INTO archived_orders SELECT * FROM moved;`!

## Exercise 4 (debugging): Unfiltered UPDATE disaster

```sql
UPDATE employees SET salary = 50000; -- BUG: forgot WHERE emp_id = 7!
```

Always check your `WHERE` clause (or run inside `BEGIN; ...` first) before executing `UPDATE` or `DELETE`.

## Exercise 5 (advanced): Real-world scenario, price-list synchronization

Sync a staging price table into `catalog` using `ON CONFLICT (sku) DO UPDATE SET price_cents = EXCLUDED.price_cents WHERE catalog.price_cents IS DISTINCT FROM EXCLUDED.price_cents` so unchanged rows are not unnecessarily rewritten!

## Self-check challenge

Extend the `WITH moved AS (DELETE FROM live_orders ... RETURNING *)` CTE to also include a `moved_at` timestamp column when inserting into `archived_orders`, and verify `live_orders` contains only `'paid'` rows afterwards. Check also what `INSERT ... ON CONFLICT DO NOTHING RETURNING *` returns for skipped rows (nothing — only genuinely inserted rows appear!). Testing with an empty conflict batch confirms no spurious rows enter `daily_hits`.

#### Example: Solutions 2, 3 & 5: upsert counters, CTE move-delete and conditional upsert

```sql
CREATE TABLE daily_hits (
    day  date NOT NULL,
    path text NOT NULL,
    hits integer NOT NULL,
    PRIMARY KEY (day, path)
);

INSERT INTO daily_hits VALUES (DATE '2026-12-10', '/home', 120), (DATE '2026-12-10', '/docs', 45);
INSERT INTO daily_hits VALUES (DATE '2026-12-10', '/home', 30), (DATE '2026-12-10', '/pricing', 18)
ON CONFLICT (day, path) DO UPDATE SET hits = daily_hits.hits + EXCLUDED.hits;

SELECT day, path, hits FROM daily_hits ORDER BY path;

CREATE TABLE live_orders (order_id integer PRIMARY KEY, status text NOT NULL);
CREATE TABLE archived_orders (order_id integer PRIMARY KEY, status text NOT NULL);
INSERT INTO live_orders VALUES (1, 'paid'), (2, 'cancelled'), (3, 'cancelled');

WITH moved AS (
    DELETE FROM live_orders WHERE status = 'cancelled' RETURNING order_id, status
)
INSERT INTO archived_orders SELECT order_id, status FROM moved;

SELECT order_id, status FROM live_orders ORDER BY order_id;
SELECT order_id, status FROM archived_orders ORDER BY order_id;
```

Expected output:

```text
    day     |   path   | hits 
------------+----------+------
 2026-12-10 | /docs    |   45
 2026-12-10 | /home    |  150
 2026-12-10 | /pricing |   18
(3 rows)

 order_id | status 
----------+--------
        1 | paid
(1 row)

 order_id |  status   
----------+-----------
        2 | cancelled
        3 | cancelled
(2 rows)
```

- Combining `DELETE ... RETURNING` inside a `WITH` CTE atomically moves cancelled rows from `live_orders` to `archived_orders` in one statement.
