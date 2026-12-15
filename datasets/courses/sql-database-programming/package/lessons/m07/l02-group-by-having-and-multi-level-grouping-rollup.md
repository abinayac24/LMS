## Learning objectives

By the end of this lesson you will be able to:

- partition rows into summary buckets with `GROUP BY`,
- filter groups after aggregation with `HAVING` and explain `WHERE` vs `HAVING`,
- generate subtotals and grand totals in one query using `ROLLUP`.

## Execution order: `WHERE` -> `GROUP BY` -> `HAVING` -> `ORDER BY`

1. **`WHERE`** filters individual input rows *before* any grouping happens (fast, can use row indexes!).
2. **`GROUP BY`** collapses rows sharing the same grouping keys into one summary row per group.
3. **`HAVING`** filters the collapsed groups *after* aggregates (`COUNT`, `SUM`, `AVG`) are computed.

**Golden rule of `GROUP BY`:** every column in `SELECT` must either appear in `GROUP BY` (or be functionally dependent on a primary key in `GROUP BY`) or be wrapped inside an aggregate function (`SUM`, `MAX`, etc.).

## Subtotals with `ROLLUP`

`GROUP BY ROLLUP (region, channel)` automatically emits per-`(region, channel)` rows, per-`region` subtotals (`channel IS NULL`), and a grand total (`region IS NULL, channel IS NULL`) in a single scan!

## Real-world application and common mistakes

Finance dashboards, cohort analytics, and inventory rollups depend on `GROUP BY` + `HAVING` + `ROLLUP`. Never put a row-level filter like `WHERE region = 'North'` into `HAVING region = 'North'` — putting it in `WHERE` discards irrelevant rows early before grouping work begins! Note also that `GROUP BY` treats all `NULL` values in the grouping column as equal (putting all `NULL` rows into one single `NULL` bucket), and PostgreSQL supports `GROUPING SETS` and `CUBE` alongside `ROLLUP` when you need cross-tabbed subtotals across multiple dimensions in a single pass rather than unioning multiple `GROUP BY` queries manually across large tables.

#### Example: GROUP BY, HAVING and ROLLUP subtotals

```sql
CREATE TABLE expenses (
    id       integer PRIMARY KEY,
    dept     text NOT NULL,
    category text NOT NULL,
    cents    integer NOT NULL
);

INSERT INTO expenses VALUES
    (1, 'Eng', 'Cloud', 12000),
    (2, 'Eng', 'Cloud', 8000),
    (3, 'Eng', 'Tools', 3000),
    (4, 'Sales', 'Travel', 9500),
    (5, 'Sales', 'Tools', 1500);

-- Departments with total spend >= 12000
SELECT dept, COUNT(*) AS entries, SUM(cents) AS total_cents
FROM expenses
GROUP BY dept
HAVING SUM(cents) >= 12000
ORDER BY dept;

-- Subtotals and grand total via ROLLUP
SELECT COALESCE(dept, 'ALL DEPTS') AS dept,
       COALESCE(category, 'SUBTOTAL') AS category,
       SUM(cents) AS total_cents
FROM expenses
GROUP BY ROLLUP (dept, category)
ORDER BY dept NULLS LAST, category NULLS LAST;
```

Expected output:

```text
 dept | entries | total_cents 
------+---------+-------------
 Eng  |       3 |       23000
(1 row)

   dept    | category | total_cents 
-----------+----------+-------------
 ALL DEPTS | SUBTOTAL |       34000
 Eng       | Cloud    |       20000
 Eng       | SUBTOTAL |       23000
 Eng       | Tools    |        3000
 Sales     | SUBTOTAL |       11000
 Sales     | Tools    |        1500
 Sales     | Travel   |        9500
(7 rows)
```

- `HAVING SUM(cents) >= 12000` keeps `Eng` (`23000`) and drops `Sales` (`11000`).
- `ROLLUP (dept, category)` adds department subtotals and a grand total (`34000`) without running three separate queries.
