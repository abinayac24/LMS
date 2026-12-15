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

#### Example: Solutions 2, 3 & 5: HAVING, FILTER pivot and GROUPING/ROLLUP

```sql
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
```

Expected output:

```text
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
```

- `GROUPING(col)` returns `1` for rolled-up summary rows and `0` for ordinary grouped rows, distinguishing real `NULL` values from subtotal rows.
