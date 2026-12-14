## Learning objectives

- build multi-metric analytical summaries using `GROUP BY`, `HAVING`, `FILTER (WHERE ...)`, `STRING_AGG`, and `ROLLUP`,
- handle `NULL` values accurately when computing averages and totals,
- present deterministic, readable executive reports.

## Design notes and edge cases

Create an `orders` table (`order_id`, `region`, `rep`, `status`, `amount_cents`, `discount_cents` nullable). Write three reports: (1) per-region summary with total orders, paid orders (`FILTER`), paid revenue (`COALESCE`), and average discount across *all* orders vs non-null discounts; (2) sales reps with at least 2 paid orders sorted by paid revenue descending; and (3) a `ROLLUP(region, status)` summary table.

## Assignment: Regional sales analytics report

Write PostgreSQL 16 analytical queries over `orders` using `FILTER (WHERE ...)`, `COALESCE`, `HAVING`, `STRING_AGG`, and `ROLLUP`.

### Requirements

1. Create `orders (order_id PK, region, rep, status, amount_cents, discount_cents nullable)` and seed at least 7 varied rows including `NULL` `discount_cents` and `'cancelled'` rows.
2. Query 1: Per-region `total_orders`, `paid_orders` (`FILTER`), `paid_revenue` (`COALESCE(SUM(...) FILTER (...), 0)`), and `avg_all_discount` (`ROUND(AVG(COALESCE(discount_cents, 0)), 1)`).
3. Query 2: Per-rep paid revenue and sorted distinct regions (`STRING_AGG`), filtered with `HAVING COUNT(*) >= 2`.
4. Query 3: `ROLLUP (region, status)` revenue breakdown using `GROUPING(...)` labels.
5. Ensure every query has a deterministic `ORDER BY`.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Schema & realistic varied seed data | 15 |
| FILTER & COALESCE null-safe aggregates | 30 |
| HAVING & STRING_AGG rep leaderboard | 25 |
| ROLLUP with GROUPING labels | 20 |
| Deterministic ORDER BY & comments | 10 |

### Hints

- Use `STRING_AGG(DISTINCT region, ', ' ORDER BY region)` inside Query 2 to keep region lists sorted cleanly.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Sales analytics reference solution

```sql
CREATE TABLE orders (
    order_id       integer PRIMARY KEY,
    region         text    NOT NULL,
    rep            text    NOT NULL,
    status         text    NOT NULL CHECK (status IN ('paid', 'pending', 'cancelled')),
    amount_cents   integer NOT NULL,
    discount_cents integer
);

INSERT INTO orders VALUES
    (1, 'North', 'Asha', 'paid', 12000, 1000),
    (2, 'North', 'Asha', 'paid', 8000, NULL),
    (3, 'North', 'Cara', 'cancelled', 5000, NULL),
    (4, 'South', 'Bilal', 'paid', 15000, 1500),
    (5, 'South', 'Asha', 'paid', 9000, 500),
    (6, 'West', 'Bilal', 'paid', 11000, NULL),
    (7, 'West', 'Cara', 'pending', 7000, 0);

-- Query 1: per-region summary
SELECT region,
       COUNT(*) AS total_orders,
       COUNT(*) FILTER (WHERE status = 'paid') AS paid_orders,
       COALESCE(SUM(amount_cents) FILTER (WHERE status = 'paid'), 0) AS paid_revenue,
       ROUND(AVG(COALESCE(discount_cents, 0)), 1) AS avg_disc_all
FROM orders
GROUP BY region
ORDER BY region;

-- Query 2: reps with >= 2 paid orders
SELECT rep,
       COUNT(*) AS paid_count,
       SUM(amount_cents) AS paid_revenue,
       STRING_AGG(DISTINCT region, ', ' ORDER BY region) AS regions
FROM orders
WHERE status = 'paid'
GROUP BY rep
HAVING COUNT(*) >= 2
ORDER BY paid_revenue DESC, rep;

-- Query 3: ROLLUP breakdown
SELECT CASE WHEN GROUPING(region) = 1 THEN 'ALL' ELSE region END AS region,
       CASE WHEN GROUPING(status) = 1 THEN 'SUBTOTAL' ELSE status END AS status,
       SUM(amount_cents) AS gross_cents
FROM orders
GROUP BY ROLLUP (region, status)
ORDER BY GROUPING(region), region, GROUPING(status), status;
```

Expected output:

```text
 region | total_orders | paid_orders | paid_revenue | avg_disc_all 
--------+--------------+-------------+--------------+--------------
 North  |            3 |           2 |        20000 |        333.3
 South  |            2 |           2 |        24000 |       1000.0
 West   |            2 |           1 |        11000 |          0.0
(3 rows)

  rep  | paid_count | paid_revenue |   regions    
-------+------------+--------------+--------------
 Asha  |          3 |        29000 | North, South
 Bilal |          2 |        26000 | South, West
(2 rows)

 region |  status   | gross_cents 
--------+-----------+-------------
 North  | cancelled |        5000
 North  | paid      |       20000
 North  | SUBTOTAL  |       25000
 South  | paid      |       24000
 South  | SUBTOTAL  |       24000
 West   | paid      |       11000
 West   | pending   |        7000
 West   | SUBTOTAL  |       18000
 ALL    | SUBTOTAL  |       67000
(9 rows)
```

- Asha has 3 paid orders across `'North, South'` (`29000` cents), while Bilal has 2 paid orders across `'South, West'` (`26000` cents).
