from h import C, L, M, Q, S, links

L1 = L("INNER, LEFT, RIGHT, FULL OUTER and Self Joins", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- combine related tables accurately using `INNER JOIN`, `LEFT JOIN`, `FULL OUTER JOIN`, and `CROSS JOIN`,
- choose `LEFT JOIN` + `WHERE right.id IS NULL` (anti-join) to find unmatched parent rows,
- write **self-joins** (linking a table to itself, such as `employees` -> `manager_id`),
- avoid putting right-table filters in `WHERE` when using a `LEFT JOIN`.

## Join types compared

| Join type | Keeps unmatched left rows? | Keeps unmatched right rows? | Typical use |
|---|---|---|---|
| `INNER JOIN` | No | No | Rows with matching pairs on both sides |
| `LEFT JOIN` | Yes (right columns = `NULL`) | No | Keep all customers even with 0 orders |
| `FULL OUTER JOIN` | Yes | Yes | Reconcile two systems / find diffs on both sides |
| `CROSS JOIN` | Cartesian product ($M \times N$) | — | Generate all `(date, store)` matrix combinations |

## The classic `LEFT JOIN` + `WHERE` bug!

Suppose you want *"all customers and their paid orders (including customers with 0 paid orders)"*. If you write:
```sql
SELECT c.name, o.order_id
FROM customers c
LEFT JOIN orders o ON o.customer_id = c.customer_id
WHERE o.status = 'paid'; -- BUG: drops customers with 0 orders because NULL <> 'paid'!
```
Filtering `o.status = 'paid'` in `WHERE` turns your `LEFT JOIN` back into an `INNER JOIN`! Put the right-table condition inside the **`ON`** clause instead: `ON o.customer_id = c.customer_id AND o.status = 'paid'`.

## Self-joins

When employees reference their manager (`manager_id REFERENCES employees(emp_id)`), give the table two distinct aliases (`e` for employee, `m` for manager): `FROM employees e LEFT JOIN employees m ON m.emp_id = e.manager_id`. Notice how `LEFT JOIN` ensures the CEO (whose `manager_id` is `NULL`) remains visible instead of vanishing! Keep in mind also that SQL joins default to `INNER JOIN` when you write plain `JOIN`, whereas `LEFT OUTER JOIN` and `LEFT JOIN` are identical in meaning. Always qualify every column in multi-table joins (`e.name`, `d.dept_name`) so adding a same-named column to one table later never creates an ambiguous-column error.
""", code=[
    C("LEFT JOIN ON condition, anti-join and self-join", r"""
CREATE TABLE staff (
    emp_id     integer PRIMARY KEY,
    name       text NOT NULL,
    manager_id integer REFERENCES staff (emp_id)
);

CREATE TABLE tasks (
    task_id integer PRIMARY KEY,
    emp_id  integer REFERENCES staff (emp_id),
    done    boolean NOT NULL
);

INSERT INTO staff VALUES (1, 'Asha', NULL), (2, 'Bilal', 1), (3, 'Cara', 1), (4, 'Dev', 2);
INSERT INTO tasks VALUES (10, 2, true), (11, 2, false), (12, 3, true);

-- Self-join: every employee and their manager
SELECT e.name AS employee, COALESCE(m.name, '(CEO)') AS manager
FROM staff e
LEFT JOIN staff m ON m.emp_id = e.manager_id
ORDER BY e.emp_id;

-- LEFT JOIN keeping filter in ON + counting completed tasks per person
SELECT s.name, COUNT(t.task_id) AS completed_tasks
FROM staff s
LEFT JOIN tasks t ON t.emp_id = s.emp_id AND t.done = true
GROUP BY s.emp_id, s.name
ORDER BY s.emp_id;
""", output=r"""
 employee | manager 
----------+---------
 Asha     | (CEO)
 Bilal    | Asha
 Cara     | Asha
 Dev      | Bilal
(4 rows)

 name  | completed_tasks 
-------+-----------------
 Asha  |               0
 Bilal |               1
 Cara  |               1
 Dev   |               0
(4 rows)
""", explain=r"""
- Putting `AND t.done = true` inside `ON` keeps Asha (`0`) and Dev (`0`) in the output instead of dropping them.
"""),
], links=links("joins"))

L2 = L("Multi-Table Joins and Set Operations (UNION, INTERSECT, EXCEPT)", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- join three or more tables cleanly along foreign-key paths without creating accidental Cartesian fan-outs,
- combine query result sets vertically using `UNION`, `UNION ALL`, `INTERSECT`, and `EXCEPT`,
- explain why `UNION ALL` is faster than `UNION` when duplicates are impossible or desired.

## Joining chains and fan-out awareness

Joining `orders -> order_items -> products` walks cleanly from 1 order to $N$ items to 1 product per item. **Warning:** never join two independent 1-to-many children of the same parent (`customers -> orders` AND `customers -> support_tickets`) in the same flat `SELECT` and then `SUM(orders.total)` — every order gets multiplied by the number of tickets! Aggregate one side first (subquery/CTE) before joining.

## Set operations

While `JOIN` combines columns **horizontally**, set operations stack compatible result sets **vertically** (same number of columns and compatible types):
- **`UNION ALL`**: concatenates all rows as-is (fast, no deduplication sort/hash!).
- **`UNION`**: concatenates and removes duplicate rows.
- **`INTERSECT`**: rows present in both queries.
- **`EXCEPT`**: rows in the first query that are absent from the second.

## Real-world application and common mistakes

Data reconciliation scripts use `EXCEPT` in both directions to compare yesterday's snapshot vs today's snapshot, while activity feeds merge events from multiple tables with `UNION ALL`. Always remember that `ORDER BY` at the end of a `UNION` applies to the **entire combined result**, not just the last `SELECT`. Also remember that `UNION ALL` preserves duplicate rows and avoids an expensive sort/hash pass, so reach for `UNION ALL` whenever the branches are already disjoint (such as `'missing_in_prod'` vs `'extra_in_prod'`). Column names in a `UNION` come from the **first** `SELECT` branch.
""", code=[
    C("3-table join and UNION ALL / EXCEPT reconciliation", r"""
CREATE TABLE authors (author_id integer PRIMARY KEY, name text NOT NULL);
CREATE TABLE books (book_id integer PRIMARY KEY, title text NOT NULL);
CREATE TABLE book_authors (
    book_id   integer REFERENCES books (book_id),
    author_id integer REFERENCES authors (author_id),
    PRIMARY KEY (book_id, author_id)
);

INSERT INTO authors VALUES (1, 'Martin'), (2, 'Fowler');
INSERT INTO books VALUES (10, 'Clean Code'), (11, 'Refactoring'), (12, 'Co-Authored');
INSERT INTO book_authors VALUES (10, 1), (11, 2), (12, 1), (12, 2);

SELECT b.title, STRING_AGG(a.name, ' & ' ORDER BY a.name) AS authors
FROM books b
JOIN book_authors ba ON ba.book_id = b.book_id
JOIN authors a ON a.author_id = ba.author_id
GROUP BY b.book_id, b.title
ORDER BY b.book_id;

-- Set reconciliation: authors in system A vs system B
SELECT name FROM (VALUES ('Martin'), ('Fowler'), ('Knuth')) AS a(name)
EXCEPT
SELECT name FROM authors
ORDER BY name;
""", output=r"""
    title    |     authors     
-------------+-----------------
 Clean Code  | Martin
 Refactoring | Fowler
 Co-Authored | Fowler & Martin
(3 rows)

 name  
-------
 Knuth
(1 row)
""", explain=r"""
- `EXCEPT` cleanly identifies `'Knuth'` as present in system A but missing from `authors`.
"""),
], links=links("joins", "union"))

PRACTICE = L("Practice: Joins and Set Operations", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- write `LEFT JOIN` anti-joins, self-joins, and multi-table joins accurately,
- avoid join fan-out inflation when aggregating across multiple 1-to-many tables,
- compare datasets using `INTERSECT` and `EXCEPT`.

## Exercise 1 (beginner): Customers with zero orders (anti-join)

Use `LEFT JOIN orders ... WHERE o.order_id IS NULL` to list customers who have never placed an order.

## Exercise 2 (intermediate): Safe aggregation across two child tables

Given `users`, `posts`, and `likes`, explain why joining both at once inflates `COUNT(posts)` and compute exact `post_count` and `like_count` per user by pre-aggregating first.

## Exercise 3 (intermediate): Org chart 2-level hierarchy

Self-join `employees` twice (`e`, `mgr`, `director`) to show each employee, their direct manager, and their manager's manager.

## Exercise 4 (debugging): Filtering right table in WHERE

```sql
SELECT p.name, s.qty
FROM products p
LEFT JOIN stock s ON s.product_id = p.product_id
WHERE s.warehouse = 'East'; -- BUG: drops products not in East warehouse!
```

Move `AND s.warehouse = 'East'` into the `ON` clause so products with zero stock in `'East'` still appear with `NULL`.

## Exercise 5 (advanced): Real-world scenario, catalog drift audit

Use `EXCEPT` in a combined diff query (`'missing_in_prod'` vs `'extra_in_prod'`) via `UNION ALL` to compare staging SKUs against production SKUs.

## Self-check challenge

Extend Exercise 2's pre-aggregated CTE approach by adding a third `comments` child table and verifying that `post_count`, `like_count`, and `comment_count` all remain exact for a user with `0` posts and `2` comments. Check also how `FULL OUTER JOIN` highlights unmatched rows on both sides simultaneously during reconciliation audits across two external feeds where either system may contain orphan records.
""", code=[
    C("Solutions 1, 3 & 5: anti-join, 2-level self-join and bidirectional EXCEPT diff", r"""
CREATE TABLE customers (cid integer PRIMARY KEY, name text NOT NULL);
CREATE TABLE orders (oid integer PRIMARY KEY, cid integer REFERENCES customers (cid));
INSERT INTO customers VALUES (1, 'Asha'), (2, 'Bilal'), (3, 'Cara');
INSERT INTO orders VALUES (100, 1), (101, 1);

-- Ex1: customers with zero orders
SELECT c.cid, c.name
FROM customers c
LEFT JOIN orders o ON o.cid = c.cid
WHERE o.oid IS NULL
ORDER BY c.cid;

-- Ex5: bidirectional catalog diff using EXCEPT + UNION ALL
CREATE TABLE staging_skus (sku text PRIMARY KEY);
CREATE TABLE prod_skus (sku text PRIMARY KEY);
INSERT INTO staging_skus VALUES ('A1'), ('B2'), ('C3');
INSERT INTO prod_skus VALUES ('A1'), ('C3'), ('D4');

(SELECT 'missing_in_prod' AS status, sku FROM (SELECT sku FROM staging_skus EXCEPT SELECT sku FROM prod_skus) m)
UNION ALL
(SELECT 'extra_in_prod' AS status, sku FROM (SELECT sku FROM prod_skus EXCEPT SELECT sku FROM staging_skus) e)
ORDER BY status, sku;
""", output=r"""
 cid | name  
-----+-------
   2 | Bilal
   3 | Cara
(2 rows)

     status      | sku 
-----------------+-----
 extra_in_prod   | D4
 missing_in_prod | B2
(2 rows)
""", explain=r"""
- The anti-join returns Bilal and Cara cleanly; the bidirectional `EXCEPT` diff identifies `'B2'` missing from prod and `'D4'` extra in prod.
"""),
])

QUIZ = L("Quiz: Joins and Set Operations", 20, r"""
## Learning objectives

- test your understanding of `INNER`/`LEFT`/`FULL OUTER`/`CROSS` joins, self-joins, join fan-outs, and `UNION`/`INTERSECT`/`EXCEPT`.

Answer every question before checking the answer key below.
""", quiz=[
    Q("mcq", "What happens when you add `WHERE right_table.status = 'active'` to a `LEFT JOIN`?", 2,
      "Unmatched rows have `NULL` for `right_table.status`, which fails `= 'active'` and turns the `LEFT JOIN` into an `INNER JOIN`.",
      options=["Unmatched rows still appear with NULL", "PostgreSQL throws a syntax error", "Unmatched left rows are dropped just like INNER JOIN", "Only NULL rows appear"]),
    Q("mcq", "Which join pattern finds rows in table A that have NO matching row in table B?", 1,
      "An anti-join uses `LEFT JOIN B ON ... WHERE B.pk IS NULL` (or `NOT EXISTS`).",
      options=["CROSS JOIN B", "LEFT JOIN B ... WHERE B.pk IS NULL", "INNER JOIN B", "RIGHT JOIN B"]),
    Q("truefalse", "`UNION ALL` removes duplicate rows between the two queries just like `UNION`.", False,
      "`UNION` deduplicates rows (requiring a sort or hash), whereas `UNION ALL` keeps all rows directly and is faster."),
    Q("fill", "Which set operator returns rows present in the first query that do NOT appear in the second query?", "EXCEPT",
      "`Q1 EXCEPT Q2` computes set difference."),
    Q("debug", "Why does joining `customers -> orders` AND `customers -> tickets` in one query cause `SUM(orders.amount)` to be too high?",
      "If a customer has 2 orders and 3 tickets, the join creates 2 x 3 = 6 rows, counting every order 3 times (Cartesian fan-out).",
      "Aggregate `orders` and `tickets` in separate subqueries/CTEs before joining to `customers`."),
    Q("mcq", "What is required to write a self-join on a single table `employees`?", 0,
      "Give the same table two distinct aliases (such as `e` and `m`) so columns are unambiguous.",
      options=["Two distinct table aliases in FROM/JOIN", "A materialized view", "A temporary copy of the table", "FULL OUTER JOIN"]),
    Q("short", "When is `FULL OUTER JOIN` useful in data engineering?",
      "When reconciling two datasets (e.g., billing vs ledger) to see matched pairs plus rows missing from either side in one pass.",
      "Rows present only on the left or only on the right show `NULL` on the opposite side."),
])

ASSIGN = L("Assignment: University Enrolment & Transcript Joins", 55, r"""
## Learning objectives

- join 4 normalized tables (`students`, `courses`, `sections`, `enrolments`) accurately,
- handle unmatched courses (`0` students enrolled) via `LEFT JOIN` and pre-aggregated subqueries to avoid fan-outs,
- audit enrolment gaps using `EXCEPT`.

## Design notes and edge cases

Build a small university schema with `students`, `courses` (including a course with 0 enrolments!), `enrolments`, and `prerequisites` (a self-referencing relationship between courses!). Write three reports: (1) every course with enrolled student count (showing `0` for empty courses), (2) each course alongside its optional prerequisite course title via self-join, and (3) students eligible for a course (`required` minus already enrolled via `EXCEPT`).
""", assignment={
    "title": "University transcript & prerequisite joins",
    "brief": "Create `students`, `courses` (with optional `prereq_code` self-reference), and `enrolments`, then produce zero-safe enrolment counts, prerequisite mappings, and `EXCEPT` gap checks.",
    "requirements": [
        "Create `courses (course_code PK, title, credits, prereq_code nullable REFERENCES courses)`, `students (student_id PK, name)`, and `enrolments (student_id, course_code, grade nullable)`.",
        "Seed at least 4 courses (1 with zero enrolments and 2 referencing prerequisites) and 4 students.",
        "Query 1: Every course with `COUNT(e.student_id)` (including `0` for empty courses) sorted by `course_code`.",
        "Query 2: Self-join `courses` to list `course_code`, `title`, and `COALESCE(prereq.title, 'None')`.",
        "Query 3: Use `EXCEPT` to list student IDs not yet enrolled in `'SQL-201'`.",
    ],
    "rubric": [("Schema with self-FK & junction table", 20), ("Zero-safe LEFT JOIN aggregation", 25),
               ("Self-join prerequisite report", 25), ("EXCEPT enrolment gap query", 20),
               ("Deterministic ORDER BY & comments", 10)],
    "hints": ["Use `COUNT(e.student_id)` instead of `COUNT(*)` on `LEFT JOIN` so unmatched courses count `0` rather than `1`!"],
    "solution": C("University joins reference solution", r"""
CREATE TABLE courses (
    course_code text PRIMARY KEY,
    title       text NOT NULL,
    credits     integer NOT NULL,
    prereq_code text REFERENCES courses (course_code)
);

CREATE TABLE students (
    student_id integer PRIMARY KEY,
    name       text NOT NULL
);

CREATE TABLE enrolments (
    student_id  integer REFERENCES students (student_id),
    course_code text    REFERENCES courses (course_code),
    grade       text,
    PRIMARY KEY (student_id, course_code)
);

INSERT INTO courses VALUES
    ('SQL-101', 'SQL Foundations', 4, NULL),
    ('SQL-201', 'Query Tuning', 4, 'SQL-101'),
    ('PY-101', 'Python Basics', 3, NULL),
    ('DB-301', 'Distributed DB', 4, 'SQL-201');

INSERT INTO students VALUES (1, 'Asha'), (2, 'Bilal'), (3, 'Cara'), (4, 'Dev');
INSERT INTO enrolments VALUES
    (1, 'SQL-101', 'A'),
    (2, 'SQL-101', 'B'),
    (1, 'SQL-201', NULL),
    (3, 'PY-101', 'A');

-- Query 1: courses with enrolled count (including 0 for DB-301)
SELECT c.course_code, c.title, COUNT(e.student_id) AS enrolled
FROM courses c
LEFT JOIN enrolments e ON e.course_code = c.course_code
GROUP BY c.course_code, c.title
ORDER BY c.course_code;

-- Query 2: self-join for prerequisites
SELECT c.course_code, c.title, COALESCE(p.title, 'None') AS prerequisite
FROM courses c
LEFT JOIN courses p ON p.course_code = c.prereq_code
ORDER BY c.course_code;

-- Query 3: students not enrolled in SQL-201
SELECT student_id FROM students
EXCEPT
SELECT student_id FROM enrolments WHERE course_code = 'SQL-201'
ORDER BY student_id;
""", output=r"""
 course_code |      title      | enrolled 
-------------+-----------------+----------
 DB-301      | Distributed DB  |        0
 PY-101      | Python Basics   |        1
 SQL-101     | SQL Foundations |        2
 SQL-201     | Query Tuning    |        1
(4 rows)

 course_code |      title      |  prerequisite   
-------------+-----------------+-----------------
 DB-301      | Distributed DB  | Query Tuning
 PY-101      | Python Basics   | None
 SQL-101     | SQL Foundations | None
 SQL-201     | Query Tuning    | SQL Foundations
(4 rows)

 student_id 
------------
          2
          3
          4
(3 rows)
""", explain=r"""
- `COUNT(e.student_id)` returns `0` for `DB-301` because `NULL` is ignored by `COUNT(col)`.
- `EXCEPT` returns students `2`, `3`, and `4` who are not yet enrolled in `SQL-201`.
"""),
})

MODULE = M("Joining Multiple Tables and Set Operations", "INNER, LEFT, RIGHT, FULL OUTER and self-joins, multi-table joins and UNION/INTERSECT/EXCEPT.", [
    S("Concepts", "Joins and set operations.", [L1, L2]),
    S("Practice", "Exercises on joins and set diffs.", [PRACTICE]),
    S("Assessment", "Quiz and assignment for module 8.", [QUIZ, ASSIGN]),
])
