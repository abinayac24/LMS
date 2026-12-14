## Learning objectives

- join 4 normalized tables (`students`, `courses`, `sections`, `enrolments`) accurately,
- handle unmatched courses (`0` students enrolled) via `LEFT JOIN` and pre-aggregated subqueries to avoid fan-outs,
- audit enrolment gaps using `EXCEPT`.

## Design notes and edge cases

Build a small university schema with `students`, `courses` (including a course with 0 enrolments!), `enrolments`, and `prerequisites` (a self-referencing relationship between courses!). Write three reports: (1) every course with enrolled student count (showing `0` for empty courses), (2) each course alongside its optional prerequisite course title via self-join, and (3) students eligible for a course (`required` minus already enrolled via `EXCEPT`).

## Assignment: University transcript & prerequisite joins

Create `students`, `courses` (with optional `prereq_code` self-reference), and `enrolments`, then produce zero-safe enrolment counts, prerequisite mappings, and `EXCEPT` gap checks.

### Requirements

1. Create `courses (course_code PK, title, credits, prereq_code nullable REFERENCES courses)`, `students (student_id PK, name)`, and `enrolments (student_id, course_code, grade nullable)`.
2. Seed at least 4 courses (1 with zero enrolments and 2 referencing prerequisites) and 4 students.
3. Query 1: Every course with `COUNT(e.student_id)` (including `0` for empty courses) sorted by `course_code`.
4. Query 2: Self-join `courses` to list `course_code`, `title`, and `COALESCE(prereq.title, 'None')`.
5. Query 3: Use `EXCEPT` to list student IDs not yet enrolled in `'SQL-201'`.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Schema with self-FK & junction table | 20 |
| Zero-safe LEFT JOIN aggregation | 25 |
| Self-join prerequisite report | 25 |
| EXCEPT enrolment gap query | 20 |
| Deterministic ORDER BY & comments | 10 |

### Hints

- Use `COUNT(e.student_id)` instead of `COUNT(*)` on `LEFT JOIN` so unmatched courses count `0` rather than `1`!

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: University joins reference solution

```sql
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
```

Expected output:

```text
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
```

- `COUNT(e.student_id)` returns `0` for `DB-301` because `NULL` is ignored by `COUNT(col)`.
- `EXCEPT` returns students `2`, `3`, and `4` who are not yet enrolled in `SQL-201`.
