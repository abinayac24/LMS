## Learning objectives

By the end of this lesson you will be able to:

- summarize datasets with `COUNT`, `SUM`, `AVG`, `MIN`, `MAX`, `STRING_AGG`, and `ARRAY_AGG`,
- contrast `COUNT(*)` (counts all rows) with `COUNT(col)` (ignores `NULL`) and `COUNT(DISTINCT col)`,
- compute conditional sub-counts cleanly using PostgreSQL's `FILTER (WHERE ...)` clause.

## How aggregates handle NULL

Every aggregate function except `COUNT(*)` **ignores `NULL` values**!
- `COUNT(*)` counts rows even if every column is `NULL`.
- `COUNT(discount)` counts only rows where `discount IS NOT NULL`.
- `AVG(discount)` divides only by the number of **non-null** rows — NOT total rows! If missing values represent zero, write `AVG(COALESCE(discount, 0))`.

## Conditional aggregation with `FILTER (WHERE ...)`

PostgreSQL supports the SQL-standard `FILTER (WHERE ...)` clause on any aggregate, making pivot-style reports dramatically cleaner than `SUM(CASE WHEN ... THEN 1 ELSE 0 END)`:

```sql
SELECT
    COUNT(*) AS total_orders,
    COUNT(*) FILTER (WHERE status = 'paid') AS paid_orders,
    COALESCE(SUM(total_cents) FILTER (WHERE status = 'paid'), 0) AS paid_revenue
FROM orders;
```

## Dialect notes and common mistakes

PostgreSQL and SQLite support `FILTER (WHERE ...)`; MySQL and SQL Server still require `CASE WHEN` inside `SUM`/`COUNT`. Remember also that `SUM(col)` returns `NULL` (not `0`) when zero non-null rows match, so wrap totals in `COALESCE(SUM(...), 0)`. Likewise, `AVG(col)` returns `NULL` on empty sets and ignores `NULL` inputs — if `NULL` means `0` in your domain (such as unapplied discounts), write `AVG(COALESCE(col, 0))` explicitly. For `STRING_AGG` and `ARRAY_AGG`, always include an `ORDER BY` inside the aggregate call (`STRING_AGG(name, ', ' ORDER BY name)`) so results stay reproducible across runs and platforms without relying on physical heap scan order, which can change after row updates, concurrent inserts, or table vacuuming!

#### Example: Aggregates, COUNT(*) vs COUNT(col), STRING_AGG and FILTER

```sql
CREATE TABLE sales (
    sale_id   integer PRIMARY KEY,
    region    text    NOT NULL,
    rep       text,
    amount    integer NOT NULL,
    channel   text    NOT NULL
);

INSERT INTO sales VALUES
    (1, 'North', 'Asha', 200, 'web'),
    (2, 'North', NULL,   100, 'store'),
    (3, 'South', 'Bilal', 350, 'web'),
    (4, 'South', 'Bilal', 150, 'web');

SELECT
    COUNT(*) AS all_rows,
    COUNT(rep) AS with_rep,
    COUNT(DISTINCT rep) AS unique_reps,
    SUM(amount) AS total_amount,
    COUNT(*) FILTER (WHERE channel = 'web') AS web_sales,
    STRING_AGG(DISTINCT region, ', ' ORDER BY region) AS regions
FROM sales;
```

Expected output:

```text
 all_rows | with_rep | unique_reps | total_amount | web_sales |   regions    
----------+----------+-------------+--------------+-----------+--------------
        4 |        3 |           2 |          800 |         3 | North, South
(1 row)
```

- `all_rows` is `4`, `with_rep` is `3` (row 2 has `NULL` rep), and `unique_reps` is `2` (`Asha`, `Bilal`).
- `STRING_AGG(DISTINCT region, ', ' ORDER BY region)` sorts aggregated strings deterministically.
