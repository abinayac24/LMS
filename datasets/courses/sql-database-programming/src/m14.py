from h import C, L, M, Q, S, links

L1 = L("Database Design and Normalization (1NF, 2NF, 3NF, BCNF)", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- identify **insertion, update, and deletion anomalies** in unnormalized tables,
- normalize schemas step-by-step through **1NF**, **2NF**, **3NF**, and **BCNF**,
- model 1-to-1, 1-to-many, and many-to-many relationships cleanly with junction tables.

## Why normalization prevents bugs

Imagine storing `(order_id, customer_name, customer_email, product_name, price)` in one flat table:
- **Update anomaly:** changing a customer's email forces updating 200 historical order rows; missing one creates contradictions!
- **Insertion anomaly:** you cannot store a new customer until they place an order.
- **Deletion anomaly:** deleting a customer's only order erases the customer's email too!

## The normal forms in plain language

1. **1NF (First Normal Form):** every column holds one atomic value (no comma-separated `'tags: a,b,c'` strings where relational querying is needed) and rows have a primary key.
2. **2NF (Second Normal Form):** applies to composite primary keys — every non-key column must depend on the **whole** composite key, not just part of it (e.g., `product_name` depends only on `product_id`, not `(order_id, product_id)`).
3. **3NF (Third Normal Form):** no transitive dependencies — non-key columns depend *only* on the primary key (`"every non-key attribute depends on the key, the whole key, and nothing but the key"`). Example: storing `dept_name` inside `employees` depends on `dept_id`, not `emp_id`; move `dept_name` to `departments`.
4. **BCNF (Boyce-Codd Normal Form):** every determinant (any column set that uniquely determines another) must be a candidate key.

## Common mistakes

- Packing comma-separated IDs (`'12,15,28'`) into one `text` column instead of a proper many-to-many junction table — breaking foreign keys, indexes, and joins!
- Forgetting to snapshot point-in-time historical values (e.g., copying `unit_price_cents` onto `order_items` at purchase time is NOT a normalization mistake — past order prices are an attribute of the order line, independent of future catalog price changes!).
""", code=[
    C("Refactoring an unnormalized flat table into 3NF tables", r"""
-- Normalized 3NF design for orders: customers, products, orders, order_items
CREATE TABLE customers (
    customer_id integer PRIMARY KEY,
    name        text NOT NULL,
    email       text NOT NULL UNIQUE
);

CREATE TABLE products (
    product_id  integer PRIMARY KEY,
    name        text    NOT NULL,
    list_cents  integer NOT NULL CHECK (list_cents > 0)
);

CREATE TABLE orders (
    order_id    integer PRIMARY KEY,
    customer_id integer NOT NULL REFERENCES customers (customer_id),
    ordered_on  date    NOT NULL
);

CREATE TABLE order_items (
    order_id         integer NOT NULL REFERENCES orders (order_id),
    product_id       integer NOT NULL REFERENCES products (product_id),
    qty              integer NOT NULL CHECK (qty > 0),
    paid_unit_cents  integer NOT NULL CHECK (paid_unit_cents > 0),
    PRIMARY KEY (order_id, product_id)
);

INSERT INTO customers VALUES (1, 'Asha', 'asha@shop.test');
INSERT INTO products VALUES (10, 'Keyboard', 8000);
INSERT INTO orders VALUES (100, 1, DATE '2026-12-01');
INSERT INTO order_items VALUES (100, 10, 2, 8000);

-- Updating product catalog price tomorrow leaves historical order_items.paid_unit_cents accurate!
UPDATE products SET list_cents = 9500 WHERE product_id = 10;

SELECT o.order_id, c.name, p.name AS product, oi.qty, oi.paid_unit_cents, p.list_cents AS current_list
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id
JOIN order_items oi ON oi.order_id = o.order_id
JOIN products p ON p.product_id = oi.product_id;
""", output=r"""
 order_id | name | product  | qty | paid_unit_cents | current_list 
----------+------+----------+-----+-----------------+--------------
      100 | Asha | Keyboard |   2 |            8000 |         9500
(1 row)
""", explain=r"""
- Updating `products.list_cents` to `9500` updates in one place (no update anomaly), while `order_items.paid_unit_cents` preserves the exact `8000` price paid on `2026-12-01`.
"""),
], links=links("constraints", "joins"))

L2 = L("Schema Patterns, Generated Columns and Intentional Denormalization", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- choose cleanly between normalized schemas and deliberate **denormalization** (caching summaries, materialized views, generated columns),
- use PostgreSQL **generated columns** (`GENERATED ALWAYS AS (...) STORED`) and `jsonb` selectively without breaking relational integrity,
- model audit timestamps, soft deletes, and polymorphic/subtype patterns cleanly.

## When deliberate denormalization makes sense

Start with a clean 3NF schema. Only denormalize when **measured query benchmarks** show an unavoidable bottleneck (such as scanning 50 million `order_items` rows on every page load to display `order_count` or `total_cents`). Safe ways to denormalize in PostgreSQL:
1. **Materialized views** (`REFRESH MATERIALIZED VIEW`) for analytical dashboards.
2. **Stored generated columns** (`total_cents integer GENERATED ALWAYS AS (qty * unit_price_cents) STORED`) — always in sync, zero trigger bugs!
3. **Summary columns** maintained transactionally by stored procedures or triggers.

## Using `jsonb` wisely in PostgreSQL

PostgreSQL's `jsonb` type is brilliant for sparse, schema-flexible metadata (like third-party webhook payloads or custom product attributes such as `{"wattage": 65, "ports": 4}`). Never shove core relational foreign keys (`customer_id`, `order_id`, `status`) inside `jsonb` — keep core keys as typed columns with `FOREIGN KEY` and `CHECK` constraints!

## Real-world application and common mistakes

SaaS applications keep billing, auth, and core entities strictly in 3NF tables while storing optional user UI preferences or integration metadata in a `jsonb` column indexed with GIN. Beware of soft deletes (`deleted_at timestamptz`): unique constraints like `UNIQUE (email)` block re-registering deleted emails unless you use a **partial unique index**: `CREATE UNIQUE INDEX uq_active_email ON users (email) WHERE deleted_at IS NULL;`!
""", code=[
    C("Generated column, partial unique index for soft-delete and jsonb metadata", r"""
CREATE TABLE users (
    user_id    integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    email      text NOT NULL,
    prefs      jsonb NOT NULL DEFAULT '{}'::jsonb,
    deleted_at timestamptz
);

-- Allow re-registering an email once the previous row was soft-deleted
CREATE UNIQUE INDEX uq_users_active_email ON users (email) WHERE deleted_at IS NULL;

CREATE TABLE invoice_lines (
    line_id    integer PRIMARY KEY,
    qty        integer NOT NULL CHECK (qty > 0),
    unit_cents integer NOT NULL CHECK (unit_cents > 0),
    line_cents integer GENERATED ALWAYS AS (qty * unit_cents) STORED
);

INSERT INTO users (email, prefs) VALUES ('asha@app.test', '{"theme": "dark"}');
UPDATE users SET deleted_at = now() WHERE email = 'asha@app.test';
INSERT INTO users (email, prefs) VALUES ('asha@app.test', '{"theme": "light"}'); -- succeeds!

INSERT INTO invoice_lines (line_id, qty, unit_cents) VALUES (1, 3, 1500), (2, 2, 4200);

SELECT user_id, email, prefs->>'theme' AS theme, deleted_at IS NOT NULL AS is_deleted
FROM users ORDER BY user_id;
SELECT line_id, qty, unit_cents, line_cents FROM invoice_lines ORDER BY line_id;
""", output=r"""
 user_id |     email     | theme | is_deleted 
---------+---------------+-------+------------
       1 | asha@app.test | dark  | t
       2 | asha@app.test | light | f
(2 rows)

 line_id | qty | unit_cents | line_cents 
---------+-----+------------+------------
       1 |   3 |       1500 |       4500
       2 |   2 |       4200 |       8400
(2 rows)
""", explain=r"""
- `uq_users_active_email` enforces uniqueness only among active (`deleted_at IS NULL`) rows, solving the classic soft-delete re-registration bug!
- `line_cents` is computed and persisted automatically via `GENERATED ALWAYS AS (...) STORED`.
"""),
], links=links("indexes", "constraints"))

PRACTICE = L("Practice: Database Design and Normalization", 55, r"""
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
""", code=[
    C("Solutions 1 & 2: 3NF normalization of tags and university schema", r"""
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
""", output=r"""
 student_id | name  |   title   |    dept_name     | grade 
------------+-------+-----------+------------------+-------
          1 | Asha  | Databases | Computer Science | A
          2 | Bilal | Databases | Computer Science | B+
(2 rows)
""", explain=r"""
- `dept_name` lives strictly in `departments` (3NF), `students.name` lives in `students` (2NF), and `enrolments` holds only `(student_id, course_code, grade)`.
"""),
])

QUIZ = L("Quiz: Database Design and Normalization", 20, r"""
## Learning objectives

- test your understanding of 1NF, 2NF, 3NF, update/insertion/deletion anomalies, generated columns, and partial unique indexes.

Answer every question before checking the answer key below.
""", quiz=[
    Q("mcq", "Storing `'python,sql,docker'` inside a single `skills text` column when you need to query and index individual skills violates which normal form?", 0,
      "1NF requires atomic column values rather than multi-valued lists packed into one field.",
      options=["1NF", "2NF", "3NF", "BCNF"]),
    Q("mcq", "In `order_items (order_id, product_id, qty, product_name)`, which normal form is violated by storing `product_name` here?", 1,
      "`product_name` depends only on `product_id` (part of the composite primary key), violating 2NF.",
      options=["1NF", "2NF", "3NF", "None — it is fully normalized"]),
    Q("truefalse", "Copying `unit_price_cents` from `products` into `order_items` at purchase time is an error because it duplicates the price.", False,
      "Historical purchase price is a property of the order line at that moment in time and must NOT change when catalog prices change later."),
    Q("fill", "To enforce `UNIQUE (email)` only for active rows (`deleted_at IS NULL`), create a ______ unique index.", "partial",
      "`CREATE UNIQUE INDEX ... ON tbl (email) WHERE deleted_at IS NULL` is a partial unique index."),
    Q("debug", "Why does storing `dept_name` inside `employees (emp_id, name, dept_id, dept_name)` violate 3NF?",
      "`dept_name` depends transitively on `dept_id` rather than directly on `emp_id`, causing update anomalies when a department is renamed.",
      "Move `dept_name` into a `departments (dept_id, dept_name)` table."),
    Q("mcq", "Which PostgreSQL feature automatically maintains `line_total = qty * price` on disk without writing a trigger?", 2,
      "`GENERATED ALWAYS AS (qty * price) STORED` updates automatically on insert/update.",
      options=["MATERIALIZED VIEW", "CHECK constraint", "STORED generated column", "UNIQUE index"]),
    Q("short", "When is `jsonb` appropriate vs relational columns in PostgreSQL?",
      "Use typed relational columns and foreign keys for core entities, relationships, and constrained fields; reserve `jsonb` for sparse, varying per-item attributes or external webhook payloads.",
      "Relational columns enforce constraints and join efficiently."),
])

ASSIGN = L("Assignment: Refactoring a Messy Spreadsheet into 3NF", 60, r"""
## Learning objectives

- take an unnormalized clinic-appointment spreadsheet and design a clean 3NF PostgreSQL 16 schema,
- eliminate insertion, update, and deletion anomalies using foreign keys and junction/detail tables,
- use a `STORED` generated column and partial unique index for active appointments.

## Design notes and edge cases

Given flat spreadsheet data containing `(patient_name, patient_phone, doctor_name, specialty, appt_date, slot_code, fee_cents, notes, cancelled_at)`, normalize it into `specialties`, `doctors`, `patients`, and `appointments`. Add a partial unique index `WHERE cancelled_at IS NULL` so a doctor cannot have two active bookings in the same `(doctor_id, appt_date, slot_code)` yet a cancelled slot can be re-booked cleanly!
""", assignment={
    "title": "Clinic 3NF schema refactoring",
    "brief": "Normalize clinic booking data into `specialties`, `doctors`, `patients`, and `appointments` with a generated `taxed_fee_cents` column and partial unique slot index.",
    "requirements": [
        "Create `specialties`, `doctors` (referencing `specialties`), `patients`, and `appointments` in 3NF.",
        "Add a `STORED` generated column `total_cents` (`fee_cents + fee_cents / 10`) on `appointments`.",
        "Create a partial unique index on `appointments (doctor_id, appt_date, slot_code) WHERE cancelled_at IS NULL`.",
        "Seed sample rows, cancel one appointment, and re-book the freed slot successfully.",
        "Query an appointment schedule joining all 4 tables sorted by `appt_date, slot_code`.",
    ],
    "rubric": [("Clean 3NF table decomposition", 30), ("STORED generated column", 20),
               ("Partial unique index for re-booking cancelled slots", 25), ("Seed & re-booking verification", 15),
               ("Multi-table schedule query & ORDER BY", 10)],
    "hints": ["Use `cancelled_at timestamptz` defaulting to `NULL` so cancelled appointments keep audit history without blocking slot reuse."],
    "solution": C("Clinic 3NF schema reference solution", r"""
CREATE TABLE specialties (
    specialty_id integer PRIMARY KEY,
    name         text NOT NULL UNIQUE
);

CREATE TABLE doctors (
    doctor_id    integer PRIMARY KEY,
    name         text    NOT NULL,
    specialty_id integer NOT NULL REFERENCES specialties (specialty_id)
);

CREATE TABLE patients (
    patient_id integer PRIMARY KEY,
    name       text NOT NULL,
    phone      text NOT NULL UNIQUE
);

CREATE TABLE appointments (
    appt_id      integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    doctor_id    integer NOT NULL REFERENCES doctors (doctor_id),
    patient_id   integer NOT NULL REFERENCES patients (patient_id),
    appt_date    date    NOT NULL,
    slot_code    text    NOT NULL,
    fee_cents    integer NOT NULL CHECK (fee_cents > 0),
    total_cents  integer GENERATED ALWAYS AS (fee_cents + fee_cents / 10) STORED,
    cancelled_at timestamptz
);

CREATE UNIQUE INDEX uq_active_doctor_slot
ON appointments (doctor_id, appt_date, slot_code)
WHERE cancelled_at IS NULL;

INSERT INTO specialties VALUES (1, 'Cardiology'), (2, 'Dermatology');
INSERT INTO doctors VALUES (10, 'Dr. Mehta', 1), (11, 'Dr. Lin', 2);
INSERT INTO patients VALUES (100, 'Asha', '555-0101'), (101, 'Bilal', '555-0102');

INSERT INTO appointments (doctor_id, patient_id, appt_date, slot_code, fee_cents)
VALUES (10, 100, DATE '2026-12-15', '09:00', 5000);

-- Cancel Asha's slot and re-book the exact same doctor/date/slot for Bilal
UPDATE appointments SET cancelled_at = now() WHERE appt_id = 1;

INSERT INTO appointments (doctor_id, patient_id, appt_date, slot_code, fee_cents)
VALUES (10, 101, DATE '2026-12-15', '09:00', 5000),
       (11, 100, DATE '2026-12-15', '10:00', 4000);

SELECT a.appt_id, d.name AS doctor, sp.name AS specialty, p.name AS patient,
       a.appt_date, a.slot_code, a.total_cents,
       (a.cancelled_at IS NOT NULL) AS cancelled
FROM appointments a
JOIN doctors d ON d.doctor_id = a.doctor_id
JOIN specialties sp ON sp.specialty_id = d.specialty_id
JOIN patients p ON p.patient_id = a.patient_id
ORDER BY a.appt_date, a.slot_code, a.appt_id;
""", output=r"""
 appt_id |  doctor   |  specialty  | patient | appt_date  | slot_code | total_cents | cancelled 
---------+-----------+-------------+---------+------------+-----------+-------------+-----------
       1 | Dr. Mehta | Cardiology  | Asha    | 2026-12-15 | 09:00     |        5500 | t
       2 | Dr. Mehta | Cardiology  | Bilal   | 2026-12-15 | 09:00     |        5500 | f
       3 | Dr. Lin   | Dermatology | Asha    | 2026-12-15 | 10:00     |        4400 | f
(3 rows)
""", explain=r"""
- Partial unique index `uq_active_doctor_slot` permits Bilal to take `09:00` after Asha's appointment is cancelled, while keeping full historical audit rows.
"""),
})

MODULE = M("Database Design and Normalization", "1NF, 2NF, 3NF, BCNF, anomaly elimination, generated columns, partial unique indexes and jsonb.", [
    S("Concepts", "Normalization, generated columns and schema design.", [L1, L2]),
    S("Practice", "Exercises on schema refactoring.", [PRACTICE]),
    S("Assessment", "Quiz and assignment for module 14.", [QUIZ, ASSIGN]),
])
