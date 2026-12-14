from h import C, L, M, Q, S, links

L1 = L("Common Table Expressions (CTEs) and Recursive Queries", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- structure complex multi-step queries readably using `WITH` Common Table Expressions (CTEs),
- chain multiple CTEs sequentially instead of nesting unreadable subqueries,
- traverse hierarchical trees and graphs (org charts, category trees, bill of materials) using `WITH RECURSIVE`.

## Named steps with `WITH` CTEs

A CTE gives a clear name to a temporary result set scoped to a single statement:

```sql
WITH paid_orders AS (
    SELECT customer_id, SUM(amount_cents) AS total_cents
    FROM orders WHERE status = 'paid' GROUP BY customer_id
),
ranked AS (
    SELECT customer_id, total_cents, RANK() OVER (ORDER BY total_cents DESC) AS rnk
    FROM paid_orders
)
SELECT * FROM ranked WHERE rnk <= 3;
```

In PostgreSQL 12+, non-recursive CTEs are inlined into the query plan by default unless you write `AS MATERIALIZED` (useful when an expensive subquery is referenced multiple times).

## Hierarchical trees with `WITH RECURSIVE`

A recursive CTE has two parts joined by `UNION ALL`:
1. **Anchor member** (base case): selects root rows (`WHERE parent_id IS NULL`).
2. **Recursive member**: joins the CTE name back to the base table (`JOIN categories c ON c.parent_id = tree.id`) to walk down level by level.

Always guard against cyclic data by tracking a `depth` limit or `path` array (`WHERE NOT (c.id = ANY(tree.path))`) so corrupted cycles cannot loop indefinitely! PostgreSQL 14+ even includes built-in `CYCLE` and `SEARCH DEPTH FIRST` / `SEARCH BREADTH FIRST` clauses for recursive CTEs.

## Real-world application and common mistakes

E-commerce category breadcrumbs, bill-of-materials explosion (computing total screw counts across nested subassemblies), and organizational reporting trees rely on `WITH RECURSIVE`. A common mistake in non-recursive CTEs is forgetting that `WITH` separates multiple CTEs with **commas** (`WITH a AS (...), b AS (...) SELECT ...`), NOT repeated `WITH` keywords! Also remember that each CTE is visible only to CTEs defined *after* it and to the final statement.
""", code=[
    C("Chained CTEs and WITH RECURSIVE category tree", r"""
CREATE TABLE categories (
    cat_id    integer PRIMARY KEY,
    name      text NOT NULL,
    parent_id integer REFERENCES categories (cat_id)
);

INSERT INTO categories VALUES
    (1, 'Electronics', NULL),
    (2, 'Computers', 1),
    (3, 'Laptops', 2),
    (4, 'Desktops', 2),
    (5, 'Audio', 1);

WITH RECURSIVE tree AS (
    SELECT cat_id, name, parent_id, 0 AS depth, name::text AS path
    FROM categories
    WHERE parent_id IS NULL
    UNION ALL
    SELECT c.cat_id, c.name, c.parent_id, t.depth + 1, t.path || ' > ' || c.name
    FROM categories c
    JOIN tree t ON t.cat_id = c.parent_id
    WHERE t.depth < 10
)
SELECT cat_id, depth, path
FROM tree
ORDER BY path;
""", output=r"""
 cat_id | depth |                path                
--------+-------+------------------------------------
      1 |     0 | Electronics
      5 |     1 | Electronics > Audio
      2 |     1 | Electronics > Computers
      4 |     2 | Electronics > Computers > Desktops
      3 |     2 | Electronics > Computers > Laptops
(5 rows)
""", explain=r"""
- The anchor selects `'Electronics'` at `depth = 0`, and the recursive step expands `'Computers'`, `'Audio'`, `'Laptops'`, and `'Desktops'` while building a breadcrumb `path`.
"""),
], links=links("cte"))

L2 = L("Window Functions: OVER, PARTITION BY, Ranking and Running Totals", 55, r"""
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
""", code=[
    C("ROW_NUMBER, DENSE_RANK, LAG and running total with ROWS frame", r"""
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
""", output=r"""
 region |    day     | rev | running_rev | delta_prev | rn 
--------+------------+-----+-------------+------------+----
 North  | 2026-12-01 | 100 |         100 |            |  3
 North  | 2026-12-02 | 150 |         250 |         50 |  1
 North  | 2026-12-03 | 120 |         370 |        -30 |  2
 South  | 2026-12-01 | 200 |         200 |            |  1
 South  | 2026-12-02 | 200 |         400 |          0 |  2
(5 rows)
""", explain=r"""
- `PARTITION BY region` resets `running_rev`, `LAG(rev)`, and `ROW_NUMBER()` independently for `'North'` and `'South'`.
- `delta_prev` is `NULL` on the first day of each region because there is no preceding row in that partition.
"""),
], links=links("window", "cte"))

PRACTICE = L("Practice: CTEs and Window Functions", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- write multi-step CTE reporting pipelines and `WITH RECURSIVE` hierarchy traversals,
- implement deduplication and top-N-per-group filters using `ROW_NUMBER()` in a CTE,
- compute 3-day moving averages and rank ties accurately.

## Exercise 1 (beginner): Top 2 earners per department

Use a CTE with `DENSE_RANK() OVER (PARTITION BY dept ORDER BY salary DESC)` and filter `WHERE dr <= 2`.

## Exercise 2 (intermediate): Deduplicating event logs

Given duplicate `(user_id, event_time, payload)` rows, keep only the latest row per `user_id` using `ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY event_time DESC, id DESC)`.

## Exercise 3 (intermediate): 3-row moving average

Compute a 3-day moving average using `AVG(val) OVER (ORDER BY day ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)`.

## Exercise 4 (debugging): Window function in WHERE

```sql
SELECT emp_id, dept, salary
FROM employees
WHERE ROW_NUMBER() OVER (PARTITION BY dept ORDER BY salary DESC) = 1; -- BUG!
```

Window functions evaluate *after* `WHERE` and `GROUP BY`, so they are forbidden inside `WHERE`. Wrap the `SELECT` with `ROW_NUMBER()` inside a `WITH ranked AS (...)` CTE and put `WHERE rn = 1` in the outer query.

## Exercise 5 (advanced): Real-world scenario, org-chart subtree salary rollup

Given an `employees (emp_id, name, manager_id, salary)` table, use `WITH RECURSIVE` to find every employee reporting (directly or indirectly) under `'VP Eng'` and compute the subtree headcount and total payroll.

## Self-check challenge

Add a 3-day moving average window query (`ROWS BETWEEN 2 PRECEDING AND CURRENT ROW`) over `daily_sales` and verify that the first day averages 1 row, the second averages 2 rows, and the third averages 3 rows cleanly.
""", code=[
    C("Solutions 1, 3 & 5: top-2 per dept, moving average and recursive org subtree", r"""
CREATE TABLE org (
    emp_id     integer PRIMARY KEY,
    name       text NOT NULL,
    manager_id integer REFERENCES org (emp_id),
    dept       text NOT NULL,
    salary     integer NOT NULL
);

INSERT INTO org VALUES
    (1, 'CEO', NULL, 'Exec', 300),
    (2, 'VP Eng', 1, 'Eng', 220),
    (3, 'Asha', 2, 'Eng', 160),
    (4, 'Bilal', 2, 'Eng', 160),
    (5, 'Cara', 3, 'Eng', 130),
    (6, 'Dev', 1, 'Sales', 180);

-- Ex1: top 2 distinct salary tiers per dept
WITH ranked AS (
    SELECT name, dept, salary,
           DENSE_RANK() OVER (PARTITION BY dept ORDER BY salary DESC) AS dr
    FROM org
)
SELECT dept, name, salary, dr FROM ranked WHERE dr <= 2 ORDER BY dept, dr, name;

-- Ex5: recursive subtree under VP Eng (emp_id = 2)
WITH RECURSIVE sub AS (
    SELECT emp_id, name, salary, 0 AS level FROM org WHERE emp_id = 2
    UNION ALL
    SELECT o.emp_id, o.name, o.salary, s.level + 1
    FROM org o JOIN sub s ON o.manager_id = s.emp_id
)
SELECT COUNT(*) AS headcount, SUM(salary) AS subtree_payroll FROM sub;
""", output=r"""
 dept  |  name  | salary | dr 
-------+--------+--------+----
 Eng   | VP Eng |    220 |  1
 Eng   | Asha   |    160 |  2
 Eng   | Bilal  |    160 |  2
 Exec  | CEO    |    300 |  1
 Sales | Dev    |    180 |  1
(5 rows)

 headcount | subtree_payroll 
-----------+-----------------
         4 |             670
(1 row)
""", explain=r"""
- `DENSE_RANK()` puts `Asha` and `Bilal` both at rank `2` (`160`), keeping both inside `dr <= 2` alongside `VP Eng` (`220`).
- `sub` gathers `VP Eng`, `Asha`, `Bilal`, and `Cara` (`headcount = 4`, `payroll = 670`).
"""),
])

QUIZ = L("Quiz: CTEs and Window Functions", 20, r"""
## Learning objectives

- test your understanding of `WITH`, `WITH RECURSIVE`, `PARTITION BY`, `ROW_NUMBER`/`RANK`/`DENSE_RANK`, `LAG`, and window frames.

Answer every question before checking the answer key below.
""", quiz=[
    Q("mcq", "If two rows tie for 1st place in `ORDER BY score DESC`, what rank does the 3rd row receive from `DENSE_RANK()` vs `RANK()`?", 1,
      "`DENSE_RANK()` assigns `1, 1, 2` (no gaps), whereas `RANK()` skips `2` and assigns `1, 1, 3`.",
      options=["DENSE_RANK gives 3; RANK gives 2", "DENSE_RANK gives 2; RANK gives 3", "Both give 2", "Both give 3"]),
    Q("mcq", "Where must you filter on the result of `ROW_NUMBER() OVER (...)`?", 2,
      "Window functions run after `WHERE`, so compute the window inside a CTE or subquery and filter in the outer `WHERE`.",
      options=["Directly inside WHERE", "Inside HAVING", "In an outer query wrapping a CTE or subquery", "Inside PARTITION BY"]),
    Q("truefalse", "A window function collapses multiple rows sharing a `PARTITION BY` value into one summary row just like `GROUP BY`.", False,
      "Window functions preserve every input row while computing over its partition window."),
    Q("fill", "To traverse a parent-child tree of arbitrary depth in SQL, start your CTE with `WITH ______ tree AS (...)`.", "RECURSIVE",
      "`WITH RECURSIVE` combines an anchor query with a self-referencing `UNION ALL` recursive step."),
    Q("debug", "Why does `SUM(amt) OVER (ORDER BY day)` produce unexpected identical totals on rows sharing the same `day`?",
      "The default frame with `ORDER BY` is `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`, which groups peer ties together; add `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`.",
      "Specify `ROWS` explicitly for strict row-by-row running totals."),
    Q("mcq", "Which window function reads a column value from the *previous* row in the partition without a self-join?", 0,
      "`LAG(col, 1)` accesses the preceding row, while `LEAD(col, 1)` accesses the following row.",
      options=["LAG", "LEAD", "FIRST_VALUE", "NTILE"]),
    Q("short", "How do you prevent infinite loops in `WITH RECURSIVE` when source data might contain an accidental parent-child cycle?",
      "Track visited IDs in a path array (`WHERE NOT (id = ANY(path))`) and/or enforce a maximum depth guard (`WHERE depth < 100`).",
      "Cycle detection ensures recursive queries always terminate safely."),
])

ASSIGN = L("Assignment: SaaS Subscription Cohort & Revenue Analytics", 60, r"""
## Learning objectives

- combine chained CTEs, `WITH RECURSIVE` date series generation (`generate_series` or recursive calendar), and window functions (`ROW_NUMBER`, `LAG`, running `SUM`),
- compute month-over-month revenue growth and top customer per plan tier,
- write clean, deterministic analytical SQL.

## Design notes and edge cases

Given `subscriptions (sub_id, customer, plan, month_start date, mrr_cents)`, build a CTE pipeline that: (1) calculates monthly MRR per plan with `LAG` month-over-month delta and cumulative running MRR per plan, (2) finds the highest-MRR customer per plan (`ROW_NUMBER`), and (3) traverses a 3-level `plan_upgrades` hierarchy via `WITH RECURSIVE` showing upgrade paths.
""", assignment={
    "title": "SaaS cohort & window analytics",
    "brief": "Analyze `subscriptions` and `plan_tiers` in PostgreSQL 16 using chained CTEs, `WITH RECURSIVE`, `LAG`, `SUM OVER (ROWS ...)`, and `ROW_NUMBER`.",
    "requirements": [
        "Create `subscriptions` and `plan_tiers (tier_id, name, base_tier_id)` with at least 6 subscription rows across 2 plans and 3 months.",
        "Report 1 (CTEs + window functions): Monthly total MRR per plan, previous month's MRR (`LAG`), MoM delta, and cumulative running MRR (`ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`).",
        "Report 2: Top customer per plan across all months using `ROW_NUMBER() OVER (PARTITION BY plan ORDER BY total_mrr DESC, customer)`.",
        "Report 3: `WITH RECURSIVE` listing all tier upgrade chains from `'Free'` down through `'Pro'` and `'Enterprise'`.",
        "Every report uses deterministic `ORDER BY`.",
    ],
    "rubric": [("Chained CTEs & schema", 20), ("LAG MoM delta & ROWS running total", 30),
               ("ROW_NUMBER top customer per plan", 25), ("WITH RECURSIVE tier hierarchy", 15),
               ("Clean formatting & deterministic ORDER BY", 10)],
    "hints": ["Aggregate `(plan, month_start)` inside a CTE first before applying `LAG` and running `SUM` over months!"],
    "solution": C("SaaS analytics reference solution", r"""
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
""", output=r"""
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
""", explain=r"""
- Aggregating `(plan, month_start)` inside `monthly` before windowing ensures `LAG` compares month-to-month totals rather than individual customer rows.
"""),
})

MODULE = M("Common Table Expressions (CTEs) and Window Functions", "WITH CTEs, recursive hierarchy traversal, ROW_NUMBER, RANK, DENSE_RANK, LAG/LEAD and window frames.", [
    S("Concepts", "CTEs, recursive queries and window functions.", [L1, L2]),
    S("Practice", "Exercises on CTEs and analytics.", [PRACTICE]),
    S("Assessment", "Quiz and assignment for module 10.", [QUIZ, ASSIGN]),
])
