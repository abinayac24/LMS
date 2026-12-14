## Learning objectives

By the end of this practice lesson you will be able to:

- spot 1NF, 2NF, and 3NF violations in legacy schemas and normalize them cleanly,
- model many-to-many relationships and soft-delete uniqueness properly,
- combine generated columns and `jsonb` attributes appropriately.

## Exercise 1 (beginner): Fixing a 1NF comma-separated column

Refactor `articles (id, title, tags_csv)` into `articles`, `tags`, and `article_tags (article_id, tag_id)`.

## Exercise 2 (intermediate): Resolving 2NF & 3NF dependencies

Given `enrolments (student_id, course_code, student_name, dept_code, dept_name, grade)`, separate out `students`, `departments`, `courses`, and `enrolments` cleanly in 3NF.

## Exercise 3 (intermediate): Soft-delete partial unique index

Create a `workspaces (id, slug, deleted_at)` table allowing a soft-deleted `slug` to be reused by a newly created workspace while forbidding two active workspaces with the same `slug`.

## Exercise 4 (debugging): Soft-delete email collision

```sql
CREATE TABLE accounts (id int PRIMARY KEY, email text UNIQUE, deleted_at timestamptz);
```

Even after setting `deleted_at = now()`, `UNIQUE` still blocks inserting a new active account with the same `email`. Drop the table-wide `UNIQUE` and replace it with `CREATE UNIQUE INDEX uq_accounts_email_active ON accounts (email) WHERE deleted_at IS NULL;`.

## Exercise 5 (advanced): Real-world scenario, flexible attributes + relational core

Design `catalog_items` with typed core columns (`sku`, `price_cents`, `category_id`) plus a `specs jsonb` column and a generated column `taxed_cents`.

## Self-check challenge

Verify that `enrolments` prevents enrolling the same `student_id` twice in the same `course_code` (`PRIMARY KEY (student_id, course_code)`) and check that renaming `'Computer Science'` in `departments` automatically updates every student transcript output in one single-row `UPDATE` with zero update anomalies.

#### Example: Solutions 1 & 2: 3NF normalization of tags and university schema

```sql
CREATE TABLE departments (
    dept_code text PRIMARY KEY,
    dept_name text NOT NULL UNIQUE
);

CREATE TABLE students (
    student_id integer PRIMARY KEY,
    name       text NOT NULL
);

CREATE TABLE courses (
    course_code text PRIMARY KEY,
    title       text NOT NULL,
    dept_code   text NOT NULL REFERENCES departments (dept_code)
);

CREATE TABLE enrolments (
    student_id  integer NOT NULL REFERENCES students (student_id),
    course_code text    NOT NULL REFERENCES courses (course_code),
    grade       text,
    PRIMARY KEY (student_id, course_code)
);

INSERT INTO departments VALUES ('CS', 'Computer Science');
INSERT INTO students VALUES (1, 'Asha'), (2, 'Bilal');
INSERT INTO courses VALUES ('SQL-101', 'Databases', 'CS');
INSERT INTO enrolments VALUES (1, 'SQL-101', 'A'), (2, 'SQL-101', 'B+');

SELECT e.student_id, s.name, c.title, d.dept_name, e.grade
FROM enrolments e
JOIN students s ON s.student_id = e.student_id
JOIN courses c ON c.course_code = e.course_code
JOIN departments d ON d.dept_code = c.dept_code
ORDER BY e.student_id;
```

Expected output:

```text
 student_id | name  |   title   |    dept_name     | grade 
------------+-------+-----------+------------------+-------
          1 | Asha  | Databases | Computer Science | A
          2 | Bilal | Databases | Computer Science | B+
(2 rows)
```

- `dept_name` lives strictly in `departments` (3NF), `students.name` lives in `students` (2NF), and `enrolments` holds only `(student_id, course_code, grade)`.
