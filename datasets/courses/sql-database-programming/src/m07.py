from h import C, L, M, Q, S, links

L1 = L("Aggregate Functions and NULL Behaviour", 45, r"""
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
""", code=[
    C("Aggregates, COUNT(*) vs COUNT(col), STRING_AGG and FILTER", r"""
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
""", output=r"""
 all_rows | with_rep | unique_reps | total_amount | web_sales |   regions    
----------+----------+-------------+--------------+-----------+--------------
        4 |        3 |           2 |          800 |         3 | North, South
(1 row)
""", explain=r"""
- `all_rows` is `4`, `with_rep` is `3` (row 2 has `NULL` rep), and `unique_reps` is `2` (`Asha`, `Bilal`).
- `STRING_AGG(DISTINCT region, ', ' ORDER BY region)` sorts aggregated strings deterministically.
"""),
], links=links("agg"))

L2 = L("GROUP BY, HAVING and Multi-Level Grouping (ROLLUP)", 50, r"""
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
""", code=[
    C("GROUP BY, HAVING and ROLLUP subtotals", r"""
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
""", output=r"""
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
""", explain=r"""
- `HAVING SUM(cents) >= 12000` keeps `Eng` (`23000`) and drops `Sales` (`11000`).
- `ROLLUP (dept, category)` adds department subtotals and a grand total (`34000`) without running three separate queries.
"""),
], links=links("groupby", "agg"))

PRACTICE = L("Practice: Aggregation and Grouping", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- write grouped reports combining `WHERE`, `GROUP BY`, `HAVING`, and `FILTER (WHERE ...)`,
- aggregate text lists deterministically with `STRING_AGG(... ORDER BY ...)`,
- diagnose missing `GROUP BY` columns and `WHERE` vs `HAVING` errors.

## Exercise 1 (beginner): Per-category product stats

Compute product count, minimum price, maximum price, and rounded average price (`ROUND(AVG(price), 2)`) per category.

## Exercise 2 (intermediate): Filtering active groups with HAVING

Find customers who placed at least 2 `'paid'` orders totaling >= `10000` cents.

## Exercise 3 (intermediate): Conditional pivot with `FILTER`

Produce one row per course showing `total_students`, `passed_count`, and `failed_count` without using `CASE WHEN`.

## Exercise 4 (debugging): Aggregate inside WHERE

```sql
SELECT customer_id, COUNT(*)
FROM orders
WHERE COUNT(*) >= 3 -- BUG: aggregates are forbidden in WHERE!
GROUP BY customer_id;
```

`WHERE` executes before `GROUP BY`, so `COUNT(*)` does not exist yet! Move the group filter to `HAVING COUNT(*) >= 3`.

## Exercise 5 (advanced): Real-world scenario, monthly & grand-total revenue rollup

Compute per-region, per-quarter revenue with `GROUP BY ROLLUP (region, quarter)` and label `NULL` summary rows cleanly using `GROUPING(region)` / `COALESCE`.

## Self-check challenge

Verify what happens when a department has `NULL` in a nullable category column alongside `ROLLUP (dept, category)`: explain why `GROUPING(category) = 1` distinguishes a genuine `NULL` category from a rolled-up subtotal row cleanly where `COALESCE` alone would mix them up. Also test `COUNT(DISTINCT student)` across multi-enrolment datasets so a student enrolled in two courses is counted once rather than twice, and confirm `HAVING COUNT(*) >= 2` drops single-row groups cleanly without affecting rows filtered earlier in `WHERE`. Check also that `SUM(amount)` returns `NULL` when zero rows match, whereas `COUNT(*)` returns `0` cleanly.
""", code=[
    C("Solutions 2, 3 & 5: HAVING, FILTER pivot and GROUPING/ROLLUP", r"""
CREATE TABLE enrolments (
    course_code text NOT NULL,
    student     text NOT NULL,
    score       integer NOT NULL
);

INSERT INTO enrolments VALUES
    ('SQL-101', 'Asha', 92),
    ('SQL-101', 'Bilal', 54),
    ('SQL-101', 'Cara', 81),
    ('JS-101', 'Asha', 88),
    ('JS-101', 'Dev', 49);

SELECT course_code,
       COUNT(*) AS total_students,
       COUNT(*) FILTER (WHERE score >= 60) AS passed,
       COUNT(*) FILTER (WHERE score < 60) AS failed,
       ROUND(AVG(score), 1) AS avg_score
FROM enrolments
GROUP BY course_code
HAVING COUNT(*) >= 2
ORDER BY course_code;

SELECT CASE WHEN GROUPING(course_code) = 1 THEN 'ALL COURSES' ELSE course_code END AS course,
       COUNT(*) AS enrolments,
       SUM(score) AS sum_scores
FROM enrolments
GROUP BY ROLLUP (course_code)
ORDER BY GROUPING(course_code), course_code;
""", output=r"""
 course_code | total_students | passed | failed | avg_score 
-------------+----------------+--------+--------+-----------
 JS-101      |              2 |      1 |      1 |      68.5
 SQL-101     |              3 |      2 |      1 |      75.7
(2 rows)

   course    | enrolments | sum_scores 
-------------+------------+------------
 JS-101      |          2 |        137
 SQL-101     |          3 |        227
 ALL COURSES |          5 |        364
(3 rows)
""", explain=r"""
- `GROUPING(col)` returns `1` for rolled-up summary rows and `0` for ordinary grouped rows, distinguishing real `NULL` values from subtotal rows.
"""),
])

QUIZ = L("Quiz: Aggregation and Grouping", 20, r"""
## Learning objectives

- test your understanding of `COUNT(*)`, `COUNT(col)`, `NULL` handling in aggregates, `GROUP BY`, `HAVING`, `FILTER`, and `ROLLUP`.

Answer every question before checking the answer key below.
""", quiz=[
    Q("output", "Given column `bonus` with values `(100, NULL, 200)`, what does `SELECT COUNT(*), COUNT(bonus), AVG(bonus) FROM t;` return?", "3, 2, 150",
      "`COUNT(*)` counts all 3 rows; `COUNT(bonus)` ignores `NULL` (2); `AVG(bonus)` averages `(100 + 200) / 2 = 150`.",
      code="-- rows: (100), (NULL), (200)"),
    Q("mcq", "In what order are clauses evaluated conceptually in a grouped query?", 1,
      "Row filtering (`WHERE`) runs first, then `GROUP BY`, then group filtering (`HAVING`), then `ORDER BY`.",
      options=["SELECT -> WHERE -> GROUP BY -> HAVING", "WHERE -> GROUP BY -> HAVING -> ORDER BY", "HAVING -> WHERE -> GROUP BY -> ORDER BY", "GROUP BY -> WHERE -> ORDER BY -> HAVING"]),
    Q("truefalse", "If zero rows match a `WHERE` filter, `SELECT SUM(amount) FROM orders WHERE 1=0;` returns `0`.", False,
      "`SUM` over zero rows returns `NULL` (while `COUNT(*)` returns `0`); wrap with `COALESCE(SUM(amount), 0)`."),
    Q("fill", "Which PostgreSQL clause lets you attach a row condition directly to a single aggregate like `COUNT(*) ______ (WHERE paid)`?", "FILTER",
      "`FILTER (WHERE ...)` computes conditional aggregates cleanly without `CASE WHEN`."),
    Q("debug", "Why does `SELECT dept, salary FROM emp GROUP BY dept;` fail to compile in PostgreSQL?",
      "`salary` is neither in `GROUP BY` nor wrapped in an aggregate function (`AVG(salary)`, `MAX(salary)`, etc.).",
      "Every selected non-grouped column must be aggregated."),
    Q("mcq", "What does `GROUP BY ROLLUP (a, b)` produce?", 2,
      "`ROLLUP (a, b)` produces `(a, b)`, `(a, NULL)` subtotals, and `(NULL, NULL)` grand total.",
      options=["Only (a, b) groups", "All 4 combinations including (NULL, b)", "(a, b), (a) subtotals, and grand total ()", "Sorted rows only"]),
    Q("short", "When should a condition be written in `WHERE` instead of `HAVING`?",
      "Whenever it tests individual row columns rather than aggregate results, because `WHERE` filters rows early before grouping work begins.",
      "Reserve `HAVING` strictly for post-aggregation conditions."),
    Q("mcq", "What does `STRING_AGG(tag, ', ' ORDER BY tag)` guarantee that `STRING_AGG(tag, ', ')` does NOT?", 0,
      "Adding `ORDER BY` inside the aggregate ensures the concatenated tags always appear in deterministic sorted order.",
      options=["Deterministic sorted order of the joined values", "Deduplication of tags", "Conversion of NULLs to empty strings", "Faster index usage"]),
])

ASSIGN = L("Assignment: Regional Sales & Cohort Analytics Report", 55, r"""
## Learning objectives

- build multi-metric analytical summaries using `GROUP BY`, `HAVING`, `FILTER (WHERE ...)`, `STRING_AGG`, and `ROLLUP`,
- handle `NULL` values accurately when computing averages and totals,
- present deterministic, readable executive reports.

## Design notes and edge cases

Create an `orders` table (`order_id`, `region`, `rep`, `status`, `amount_cents`, `discount_cents` nullable). Write three reports: (1) per-region summary with total orders, paid orders (`FILTER`), paid revenue (`COALESCE`), and average discount across *all* orders vs non-null discounts; (2) sales reps with at least 2 paid orders sorted by paid revenue descending; and (3) a `ROLLUP(region, status)` summary table.
""", assignment={
    "title": "Regional sales analytics report",
    "brief": "Write PostgreSQL 16 analytical queries over `orders` using `FILTER (WHERE ...)`, `COALESCE`, `HAVING`, `STRING_AGG`, and `ROLLUP`.",
    "requirements": [
        "Create `orders (order_id PK, region, rep, status, amount_cents, discount_cents nullable)` and seed at least 7 varied rows including `NULL` `discount_cents` and `'cancelled'` rows.",
        "Query 1: Per-region `total_orders`, `paid_orders` (`FILTER`), `paid_revenue` (`COALESCE(SUM(...) FILTER (...), 0)`), and `avg_all_discount` (`ROUND(AVG(COALESCE(discount_cents, 0)), 1)`).",
        "Query 2: Per-rep paid revenue and sorted distinct regions (`STRING_AGG`), filtered with `HAVING COUNT(*) >= 2`.",
        "Query 3: `ROLLUP (region, status)` revenue breakdown using `GROUPING(...)` labels.",
        "Ensure every query has a deterministic `ORDER BY`.",
    ],
    "rubric": [("Schema & realistic varied seed data", 15), ("FILTER & COALESCE null-safe aggregates", 30),
               ("HAVING & STRING_AGG rep leaderboard", 25), ("ROLLUP with GROUPING labels", 20),
               ("Deterministic ORDER BY & comments", 10)],
    "hints": ["Use `STRING_AGG(DISTINCT region, ', ' ORDER BY region)` inside Query 2 to keep region lists sorted cleanly."],
    "solution": C("Sales analytics reference solution", r"""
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
""", output=r"""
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
""", explain=r"""
- Asha has 3 paid orders across `'North, South'` (`29000` cents), while Bilal has 2 paid orders across `'South, West'` (`26000` cents).
"""),
})

MODULE = M("Aggregation, Grouping and Having", "Aggregate functions, NULL behaviour, FILTER (WHERE ...), GROUP BY, HAVING and ROLLUP subtotals.", [
    S("Concepts", "Aggregates, grouping and ROLLUP.", [L1, L2]),
    S("Practice", "Exercises on grouped reporting.", [PRACTICE]),
    S("Assessment", "Quiz and assignment for module 7.", [QUIZ, ASSIGN]),
])
