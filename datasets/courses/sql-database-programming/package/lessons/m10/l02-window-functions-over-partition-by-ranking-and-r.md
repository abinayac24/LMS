## Learning objectives

By the end of this lesson you will be able to:

- explain how window functions compute aggregates across related rows **without collapsing rows** like `GROUP BY`,
- rank within groups using `ROW_NUMBER()`, `RANK()`, and `DENSE_RANK()` inside `OVER (PARTITION BY ... ORDER BY ...)`,
- compute running totals, moving averages, and period-over-period comparisons using `LAG()` / `LEAD()` and frame clauses (`ROWS BETWEEN ...`).

## Why window functions are a superpower

`GROUP BY` shrinks 100 rows into 5 summary rows — you lose individual row details. A window function (`SUM(amount) OVER (PARTITION BY dept ORDER BY day)`) keeps all 100 rows while attaching each row's group total, running cumulative sum, or rank!

| Function | Behaviour on ties | Typical use |
|---|---|---|
| `ROW_NUMBER()` | Always unique (`1, 2, 3, 4`) | Pick exact top-1 per group (`WHERE rn = 1`) |
| `RANK()` | Gaps on ties (`1, 1, 3, 4`) | Competition ranking |
| `DENSE_RANK()` | No gaps (`1, 1, 2, 3`) | Distinct tier levels (top 3 salary tiers) |
| `LAG(col, 1)` / `LEAD(col, 1)` | Reads previous / next row | Day-over-day growth delta |

## Subtle frame default: `RANGE` vs `ROWS`

When you write `SUM(x) OVER (ORDER BY day)`, PostgreSQL defaults to `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`, which **combines tied `day` values together** into the same cumulative total! If you want strict row-by-row accumulation, add `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`.

## Real-world application and common mistakes

Financial ledgers, retention cohorts, and top-N-per-category APIs rely on CTE + `ROW_NUMBER()`. Remember: **window functions cannot appear in `WHERE`** (because `WHERE` runs before windowing); compute the window in a CTE first and filter `WHERE rn <= 3` in the outer `SELECT`!

#### Example: ROW_NUMBER, DENSE_RANK, LAG and running total with ROWS frame

```sql
CREATE TABLE daily_sales (
    region text NOT NULL,
    day    date NOT NULL,
    rev    integer NOT NULL,
    PRIMARY KEY (region, day)
);

INSERT INTO daily_sales VALUES
    ('North', DATE '2026-12-01', 100),
    ('North', DATE '2026-12-02', 150),
    ('North', DATE '2026-12-03', 120),
    ('South', DATE '2026-12-01', 200),
    ('South', DATE '2026-12-02', 200);

WITH enriched AS (
    SELECT region, day, rev,
           SUM(rev) OVER (PARTITION BY region ORDER BY day ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_rev,
           rev - LAG(rev) OVER (PARTITION BY region ORDER BY day) AS delta_prev,
           ROW_NUMBER() OVER (PARTITION BY region ORDER BY rev DESC, day ASC) AS rn
    FROM daily_sales
)
SELECT region, day, rev, running_rev, delta_prev, rn
FROM enriched
ORDER BY region, day;
```

Expected output:

```text
 region |    day     | rev | running_rev | delta_prev | rn 
--------+------------+-----+-------------+------------+----
 North  | 2026-12-01 | 100 |         100 |            |  3
 North  | 2026-12-02 | 150 |         250 |         50 |  1
 North  | 2026-12-03 | 120 |         370 |        -30 |  2
 South  | 2026-12-01 | 200 |         200 |            |  1
 South  | 2026-12-02 | 200 |         400 |          0 |  2
(5 rows)
```

- `PARTITION BY region` resets `running_rev`, `LAG(rev)`, and `ROW_NUMBER()` independently for `'North'` and `'South'`.
- `delta_prev` is `NULL` on the first day of each region because there is no preceding row in that partition.
