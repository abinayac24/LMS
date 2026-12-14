## Learning objectives

- combine chained CTEs, `WITH RECURSIVE` date series generation (`generate_series` or recursive calendar), and window functions (`ROW_NUMBER`, `LAG`, running `SUM`),
- compute month-over-month revenue growth and top customer per plan tier,
- write clean, deterministic analytical SQL.

## Design notes and edge cases

Given `subscriptions (sub_id, customer, plan, month_start date, mrr_cents)`, build a CTE pipeline that: (1) calculates monthly MRR per plan with `LAG` month-over-month delta and cumulative running MRR per plan, (2) finds the highest-MRR customer per plan (`ROW_NUMBER`), and (3) traverses a 3-level `plan_upgrades` hierarchy via `WITH RECURSIVE` showing upgrade paths.

## Assignment: SaaS cohort & window analytics

Analyze `subscriptions` and `plan_tiers` in PostgreSQL 16 using chained CTEs, `WITH RECURSIVE`, `LAG`, `SUM OVER (ROWS ...)`, and `ROW_NUMBER`.

### Requirements

1. Create `subscriptions` and `plan_tiers (tier_id, name, base_tier_id)` with at least 6 subscription rows across 2 plans and 3 months.
2. Report 1 (CTEs + window functions): Monthly total MRR per plan, previous month's MRR (`LAG`), MoM delta, and cumulative running MRR (`ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`).
3. Report 2: Top customer per plan across all months using `ROW_NUMBER() OVER (PARTITION BY plan ORDER BY total_mrr DESC, customer)`.
4. Report 3: `WITH RECURSIVE` listing all tier upgrade chains from `'Free'` down through `'Pro'` and `'Enterprise'`.
5. Every report uses deterministic `ORDER BY`.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Chained CTEs & schema | 20 |
| LAG MoM delta & ROWS running total | 30 |
| ROW_NUMBER top customer per plan | 25 |
| WITH RECURSIVE tier hierarchy | 15 |
| Clean formatting & deterministic ORDER BY | 10 |

### Hints

- Aggregate `(plan, month_start)` inside a CTE first before applying `LAG` and running `SUM` over months!

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: SaaS analytics reference solution

```sql
CREATE TABLE subscriptions (
    sub_id      integer PRIMARY KEY,
    customer    text    NOT NULL,
    plan        text    NOT NULL,
    month_start date    NOT NULL,
    mrr_cents   integer NOT NULL
);

CREATE TABLE plan_tiers (
    tier_id      integer PRIMARY KEY,
    name         text NOT NULL,
    base_tier_id integer REFERENCES plan_tiers (tier_id)
);

INSERT INTO plan_tiers VALUES (1, 'Free', NULL), (2, 'Pro', 1), (3, 'Team', 2), (4, 'Enterprise', 3);

INSERT INTO subscriptions VALUES
    (1, 'Acme', 'Pro', DATE '2026-10-01', 5000),
    (2, 'Beta', 'Pro', DATE '2026-10-01', 3000),
    (3, 'Acme', 'Pro', DATE '2026-11-01', 5000),
    (4, 'Cara', 'Pro', DATE '2026-12-01', 9000),
    (5, 'Delta', 'Enterprise', DATE '2026-10-01', 20000),
    (6, 'Delta', 'Enterprise', DATE '2026-11-01', 25000),
    (7, 'Echo', 'Enterprise', DATE '2026-12-01', 30000);

-- Report 1: monthly plan MRR, MoM delta and cumulative running MRR
WITH monthly AS (
    SELECT plan, month_start, SUM(mrr_cents) AS mrr
    FROM subscriptions
    GROUP BY plan, month_start
)
SELECT plan,
       month_start,
       mrr,
       LAG(mrr) OVER (PARTITION BY plan ORDER BY month_start) AS prev_mrr,
       mrr - LAG(mrr) OVER (PARTITION BY plan ORDER BY month_start) AS mom_delta,
       SUM(mrr) OVER (PARTITION BY plan ORDER BY month_start ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS cum_mrr
FROM monthly
ORDER BY plan, month_start;

-- Report 2: top customer per plan
WITH cust_totals AS (
    SELECT plan, customer, SUM(mrr_cents) AS total_mrr
    FROM subscriptions
    GROUP BY plan, customer
),
ranked AS (
    SELECT plan, customer, total_mrr,
           ROW_NUMBER() OVER (PARTITION BY plan ORDER BY total_mrr DESC, customer) AS rn
    FROM cust_totals
)
SELECT plan, customer, total_mrr FROM ranked WHERE rn = 1 ORDER BY plan;

-- Report 3: tier upgrade path via WITH RECURSIVE
WITH RECURSIVE paths AS (
    SELECT tier_id, name, 0 AS step, name::text AS chain FROM plan_tiers WHERE base_tier_id IS NULL
    UNION ALL
    SELECT p.tier_id, p.name, c.step + 1, c.chain || ' -> ' || p.name
    FROM plan_tiers p JOIN paths c ON p.base_tier_id = c.tier_id
)
SELECT step, chain FROM paths ORDER BY step;
```

Expected output:

```text
    plan    | month_start |  mrr  | prev_mrr | mom_delta | cum_mrr 
------------+-------------+-------+----------+-----------+---------
 Enterprise | 2026-10-01  | 20000 |          |           |   20000
 Enterprise | 2026-11-01  | 25000 |    20000 |      5000 |   45000
 Enterprise | 2026-12-01  | 30000 |    25000 |      5000 |   75000
 Pro        | 2026-10-01  |  8000 |          |           |    8000
 Pro        | 2026-11-01  |  5000 |     8000 |     -3000 |   13000
 Pro        | 2026-12-01  |  9000 |     5000 |      4000 |   22000
(6 rows)

    plan    | customer | total_mrr 
------------+----------+-----------
 Enterprise | Delta    |     45000
 Pro        | Acme     |     10000
(2 rows)

 step |               chain               
------+-----------------------------------
    0 | Free
    1 | Free -> Pro
    2 | Free -> Pro -> Team
    3 | Free -> Pro -> Team -> Enterprise
(4 rows)
```

- Aggregating `(plan, month_start)` inside `monthly` before windowing ensures `LAG` compares month-to-month totals rather than individual customer rows.
