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

#### Example: Solutions 1, 3 & 5: top-2 per dept, moving average and recursive org subtree

```sql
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
```

Expected output:

```text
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
```

- `DENSE_RANK()` puts `Asha` and `Bilal` both at rank `2` (`160`), keeping both inside `dr <= 2` alongside `VP Eng` (`220`).
- `sub` gathers `VP Eng`, `Asha`, `Bilal`, and `Cara` (`headcount = 4`, `payroll = 670`).
