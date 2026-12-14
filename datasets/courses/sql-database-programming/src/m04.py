from h import C, L, M, Q, S, links

L1 = L("Column and Table Constraints: NOT NULL, UNIQUE, CHECK and DEFAULT", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- enforce domain integrity directly inside PostgreSQL using `NOT NULL`, `UNIQUE`, `CHECK`, and `DEFAULT`,
- name constraints explicitly with `CONSTRAINT name ...` for readable errors and clean `ALTER TABLE` maintenance,
- distinguish column-level constraints from table-level multi-column constraints,
- compare PostgreSQL `CHECK` enforcement with older MySQL versions and SQLite quirks.

## Why enforce rules inside the database

Application validation is helpful for user experience, yet multiple services, admin scripts, and migrations often write to the same database. Putting invariants in schema constraints guarantees **zero corrupt rows** can ever slip in from any client.

| Constraint | Purpose | Example |
|---|---|---|
| `NOT NULL` | Forbids missing (`NULL`) values | `email text NOT NULL` |
| `DEFAULT expr` | Supplies a value when omitted in `INSERT` | `created_at timestamptz NOT NULL DEFAULT now()` |
| `UNIQUE` | Forbids duplicate non-null values | `UNIQUE (tenant_id, email)` |
| `CHECK (cond)` | Requires boolean condition (not `FALSE`) | `CONSTRAINT chk_price CHECK (price_cents > 0)` |

**Subtle SQL rule:** `CHECK` rejects a row only when the expression evaluates to **`FALSE`**, NOT when it evaluates to `UNKNOWN` (because of `NULL`)! Always combine `CHECK` with `NOT NULL` when `NULL` should also be forbidden.

## Dialect notes

PostgreSQL enforces `CHECK` constraints strictly on every insert and update. MySQL added real `CHECK` enforcement only in 8.0.16 (older MySQL 5.7 parsed and silently ignored `CHECK`), and SQLite allows `NULL` in `PRIMARY KEY` unless explicitly marked `NOT NULL` unless using `WITHOUT ROWID`.

## Common mistakes

- Forgetting `NOT NULL` on a `CHECK (qty > 0)` column — inserting `qty = NULL` satisfies `CHECK` because `NULL > 0` is `UNKNOWN`!
- Letting PostgreSQL auto-generate cryptic names instead of naming constraints (`CONSTRAINT chk_dates CHECK (end_date >= start_date)`).
""", code=[
    C("Table and column constraints with named CHECKs", r"""
CREATE TABLE products (
    product_id  integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sku         text    NOT NULL UNIQUE,
    name        text    NOT NULL,
    price_cents integer NOT NULL CONSTRAINT chk_price_pos CHECK (price_cents > 0),
    discount_pc integer NOT NULL DEFAULT 0 CONSTRAINT chk_disc_range CHECK (discount_pc BETWEEN 0 AND 90),
    active      boolean NOT NULL DEFAULT true
);

INSERT INTO products (sku, name, price_cents, discount_pc)
VALUES
    ('SKU-01', 'Mechanical Keyboard', 8500, 10),
    ('SKU-02', 'USB-C Hub', 4200, DEFAULT);

SELECT sku, name, price_cents, discount_pc, active
FROM products
ORDER BY sku;
""", output=r"""
  sku   |        name         | price_cents | discount_pc | active 
--------+---------------------+-------------+-------------+--------
 SKU-01 | Mechanical Keyboard |        8500 |          10 | t
 SKU-02 | USB-C Hub           |        4200 |           0 | t
(2 rows)
""", explain=r"""
- `GENERATED ALWAYS AS IDENTITY` is the SQL-standard PostgreSQL way to auto-number primary keys (equivalent to MySQL `AUTO_INCREMENT`).
- Passing `DEFAULT` for `discount_pc` or omitting `active` applies each column's `DEFAULT` expression cleanly.
"""),
], links=links("constraints"))

L2 = L("Primary Keys, Foreign Keys and Referential Actions", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- choose cleanly between natural keys, surrogate keys (`GENERATED ALWAYS AS IDENTITY` / `uuid`), and composite primary keys,
- declare `FOREIGN KEY` relationships referencing parent primary or unique keys,
- select the right referential action (`ON DELETE RESTRICT`, `CASCADE`, `SET NULL`) for real domain relationships.

## Keys and relationships

A **primary key** uniquely identifies every row in a table (`NOT NULL` + `UNIQUE`). A **foreign key** guarantees that every non-null value in a child column matches an existing row in the parent table, preventing "orphan" records.

## Referential actions on delete or update

When someone deletes a parent row (e.g., an `order` or a `department`), what should happen to referencing child rows (`order_items` or `employees`)?

| Action | Behaviour | Typical use |
|---|---|---|
| `NO ACTION` / `RESTRICT` | Rejects the delete if any child row references it (default) | Prevent deleting a customer who still has invoices |
| `ON DELETE CASCADE` | Automatically deletes referencing child rows | Deleting an `order` removes its `order_items` |
| `ON DELETE SET NULL` | Sets the child's foreign key column to `NULL` | Deleting a `manager` leaves `employees.manager_id` as `NULL` |

## Real-world application and common mistakes

E-commerce systems put `ON DELETE RESTRICT` on `customers -> orders` (never accidentally wipe financial history!) and `ON DELETE CASCADE` on `orders -> order_lines` or `users -> password_reset_tokens`. Always create an index on foreign key columns in child tables (PostgreSQL indexes the referenced `PRIMARY KEY` automatically, NOT the child's foreign key column!). Without a child-side index, deleting or updating a parent primary key triggers a full sequential scan of the child table to check for matching foreign keys! Remember also that `ON UPDATE CASCADE` can propagate key edits automatically when natural codes (such as `dept_code`) are renamed.
""", code=[
    C("Foreign keys with CASCADE and SET NULL", r"""
CREATE TABLE departments (
    dept_id integer PRIMARY KEY,
    name    text NOT NULL UNIQUE
);

CREATE TABLE employees (
    emp_id  integer PRIMARY KEY,
    name    text NOT NULL,
    dept_id integer REFERENCES departments (dept_id) ON DELETE SET NULL
);

CREATE TABLE projects (
    proj_id integer PRIMARY KEY,
    dept_id integer NOT NULL REFERENCES departments (dept_id) ON DELETE CASCADE,
    title   text NOT NULL
);

INSERT INTO departments VALUES (1, 'Engineering'), (2, 'TempOps');
INSERT INTO employees VALUES (10, 'Asha', 1), (11, 'Bilal', 2);
INSERT INTO projects VALUES (100, 1, 'Core API'), (101, 2, 'Migration');

DELETE FROM departments WHERE dept_id = 2;

SELECT emp_id, name, dept_id FROM employees ORDER BY emp_id;
SELECT proj_id, dept_id, title FROM projects ORDER BY proj_id;
""", output=r"""
 emp_id | name  | dept_id 
--------+-------+---------
     10 | Asha  |       1
     11 | Bilal |        
(2 rows)

 proj_id | dept_id |  title   
---------+---------+----------
     100 |       1 | Core API
(1 row)
""", explain=r"""
- Deleting department `2` (`TempOps`) sets Bilal's `dept_id` to `NULL` (`ON DELETE SET NULL`) while deleting project `101` (`ON DELETE CASCADE`).
"""),
], links=links("constraints"))

PRACTICE = L("Practice: Constraints and Referential Integrity", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- translate business rules into `CHECK`, `UNIQUE`, and composite `PRIMARY KEY` constraints,
- design multi-table schemas with safe `ON DELETE` policies,
- diagnose `NULL`-bypassed `CHECK` bugs and missing unique constraints.

## Exercise 1 (beginner): Student grading constraints

Create a `grades` table ensuring `score` is an integer between `0` and `100` inclusive and `letter` is in `('A','B','C','D','F')`.

## Exercise 2 (intermediate): Composite unique seat reservation

Create a `seat_bookings` table for `(flight_id, seat_code)` so the same seat on the same flight can never be booked twice, while the same `seat_code` (`'12A'`) can be booked on different flights.

## Exercise 3 (intermediate): Date-range validity check

Create a `hotel_stays` table enforcing `check_out > check_in` with a named table constraint `chk_stay_dates`.

## Exercise 4 (debugging): NULL slipping past CHECK

```sql
CREATE TABLE items (
    item_id integer PRIMARY KEY,
    qty     integer CHECK (qty >= 0) -- BUG: allows INSERT INTO items VALUES (1, NULL)!
);
```

Because `NULL >= 0` evaluates to `UNKNOWN` (not `FALSE`), PostgreSQL allows `NULL` into `qty`. Add `NOT NULL` (`qty integer NOT NULL CHECK (qty >= 0)`).

## Exercise 5 (advanced): Real-world scenario, multi-tenant user emails

In a multi-tenant SaaS app, the same email address may belong to two different companies (`tenant_id`), yet must be unique *within* a company. Use `UNIQUE (tenant_id, email)` plus a case-insensitive check or normalized lowercase constraint `CHECK (email = lower(email))`.

## Self-check challenge

Verify that inserting `'Admin@Acme.test'` (with uppercase letters) into `tenant_users` is rejected by the `CHECK` constraint, and confirm that inserting `'12A'` on flight `101` a second time raises a `unique_violation` error referencing `uq_flight_seat`.
""", code=[
    C("Solutions 1-3 & 5: constraints, composite UNIQUE and multi-tenant SaaS users", r"""
CREATE TABLE seat_bookings (
    booking_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    flight_id  integer NOT NULL,
    seat_code  text    NOT NULL,
    passenger  text    NOT NULL,
    CONSTRAINT uq_flight_seat UNIQUE (flight_id, seat_code)
);

CREATE TABLE hotel_stays (
    stay_id   integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    guest     text NOT NULL,
    check_in  date NOT NULL,
    check_out date NOT NULL,
    CONSTRAINT chk_stay_dates CHECK (check_out > check_in)
);

CREATE TABLE tenant_users (
    user_id   integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tenant_id integer NOT NULL,
    email     text    NOT NULL CHECK (email = lower(email) AND position('@' IN email) > 1),
    CONSTRAINT uq_tenant_email UNIQUE (tenant_id, email)
);

INSERT INTO seat_bookings (flight_id, seat_code, passenger)
VALUES (101, '12A', 'Asha'), (102, '12A', 'Bilal');

INSERT INTO hotel_stays (guest, check_in, check_out)
VALUES ('Cara', DATE '2026-06-10', DATE '2026-06-14');

INSERT INTO tenant_users (tenant_id, email)
VALUES (1, 'admin@acme.test'), (2, 'admin@acme.test');

SELECT flight_id, seat_code, passenger FROM seat_bookings ORDER BY flight_id;
SELECT tenant_id, email FROM tenant_users ORDER BY tenant_id;
""", output=r"""
 flight_id | seat_code | passenger 
-----------+-----------+-----------
       101 | 12A       | Asha
       102 | 12A       | Bilal
(2 rows)

 tenant_id |      email      
-----------+-----------------
         1 | admin@acme.test
         2 | admin@acme.test
(2 rows)
""", explain=r"""
- `uq_flight_seat` allows `'12A'` on flight `101` and flight `102`, while rejecting a second `'12A'` on flight `101`.
- `uq_tenant_email` scopes uniqueness per `tenant_id` and rejects uppercase/malformed emails.
"""),
])

QUIZ = L("Quiz: Constraints and Keys", 20, r"""
## Learning objectives

- test your understanding of `NOT NULL`, `UNIQUE`, `CHECK`, `PRIMARY KEY`, `FOREIGN KEY`, and referential actions.

Answer every question before checking the answer key below.
""", quiz=[
    Q("mcq", "What happens when you insert `NULL` into a column declared `age integer CHECK (age >= 18)`?", 1,
      "`NULL >= 18` evaluates to `UNKNOWN`, and `CHECK` only rejects `FALSE`. Add `NOT NULL` to forbid `NULL`.",
      options=["The INSERT is rejected", "The INSERT succeeds because CHECK only rejects FALSE", "PostgreSQL converts NULL to 18", "The table becomes corrupted"]),
    Q("mcq", "Which referential action prevents deleting a parent row while child rows still point to it?", 0,
      "`RESTRICT` (and default `NO ACTION`) blocks parent deletion when matching child rows exist.",
      options=["ON DELETE RESTRICT", "ON DELETE CASCADE", "ON DELETE SET NULL", "ON DELETE SET DEFAULT"]),
    Q("truefalse", "PostgreSQL automatically creates an index on every `FOREIGN KEY` column in the child table.", False,
      "PostgreSQL automatically indexes `PRIMARY KEY` and `UNIQUE` constraints, NOT child `FOREIGN KEY` columns — add indexes on foreign keys manually when joining or deleting parents frequently."),
    Q("fill", "In PostgreSQL 16, the SQL-standard syntax for an auto-incrementing integer primary key is `integer GENERATED ALWAYS AS ______ PRIMARY KEY`.", "IDENTITY",
      "`GENERATED ALWAYS AS IDENTITY` follows the SQL standard and replaces legacy `serial`."),
    Q("debug", "Why does `UNIQUE (email)` fail for a multi-tenant app where two organizations can invite `ops@agency.com`?",
      "A single-column `UNIQUE (email)` enforces global uniqueness across all tenants; use a composite `UNIQUE (tenant_id, email)` instead.",
      "Composite unique constraints scope uniqueness to `(tenant_id, email)`."),
    Q("mcq", "Which `ON DELETE` option is safest for `customers -> invoices` so financial records are never silently wiped?", 2,
      "`ON DELETE RESTRICT` prevents deleting a customer who still has invoices.",
      options=["ON DELETE CASCADE", "ON DELETE SET NULL", "ON DELETE RESTRICT", "No foreign key at all"]),
    Q("short", "Why is naming constraints explicitly (`CONSTRAINT chk_total CHECK (...)`) good practice?",
      "Named constraints appear clearly in database error messages and let future `ALTER TABLE ... DROP CONSTRAINT name` migrations target them reliably.",
      "Auto-generated names are harder to debug and migrate."),
])

ASSIGN = L("Assignment: E-Commerce Order & Inventory Constraints", 60, r"""
## Learning objectives

- design a 4-table relational schema enforcing business rules entirely through PostgreSQL constraints,
- combine `GENERATED ALWAYS AS IDENTITY`, `UNIQUE`, `CHECK`, `DEFAULT`, and `FOREIGN KEY` actions,
- verify constraint behaviour with sample inserts and cascading deletes.

## Design notes and edge cases

Model `customers`, `products`, `orders`, and `order_items`. Use `ON DELETE RESTRICT` between `customers` and `orders` (preserving order history), `ON DELETE CASCADE` between `orders` and `order_items`, a composite `PRIMARY KEY (order_id, product_id)` on `order_items`, and `CHECK` constraints ensuring positive quantities, non-negative prices, and valid order statuses (`'pending'`, `'paid'`, `'shipped'`, `'cancelled'`).
""", assignment={
    "title": "E-Commerce schema with constraints",
    "brief": "Create `customers`, `products`, `orders`, and `order_items` in PostgreSQL 16 with full primary/foreign keys, `CHECK` rules, `DEFAULT` values, and `ON DELETE` policies, then query an order summary.",
    "requirements": [
        "`customers` has identity PK, `name NOT NULL`, and `email NOT NULL UNIQUE`.",
        "`products` has identity PK, `sku NOT NULL UNIQUE`, `price_cents > 0`, and `stock_qty >= 0`.",
        "`orders` references `customers` with `ON DELETE RESTRICT`, defaults `status` to `'pending'`, and restricts `status` via `CHECK`.",
        "`order_items` uses composite PK `(order_id, product_id)`, references `orders` (`ON DELETE CASCADE`) and `products` (`ON DELETE RESTRICT`), with `qty > 0` and `unit_price_cents > 0`.",
        "Insert sample records, cancel/delete one test order (demonstrating `CASCADE` removes its items), and print remaining order totals.",
    ],
    "rubric": [("Four normalized tables with keys", 25), ("Named CHECK & UNIQUE constraints", 25),
               ("Accurate ON DELETE CASCADE vs RESTRICT", 25), ("Sample data & order total query", 15),
               ("Deterministic ORDER BY & formatting", 10)],
    "hints": ["Compute each order total by joining `orders`, `customers`, and `order_items` and summing `qty * unit_price_cents`."],
    "solution": C("E-commerce constraints reference solution", r"""
CREATE TABLE customers (
    customer_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name        text NOT NULL,
    email       text NOT NULL UNIQUE
);

CREATE TABLE products (
    product_id  integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sku         text    NOT NULL UNIQUE,
    name        text    NOT NULL,
    price_cents integer NOT NULL CONSTRAINT chk_prod_price CHECK (price_cents > 0),
    stock_qty   integer NOT NULL CONSTRAINT chk_prod_stock CHECK (stock_qty >= 0)
);

CREATE TABLE orders (
    order_id    integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id integer NOT NULL REFERENCES customers (customer_id) ON DELETE RESTRICT,
    status      text    NOT NULL DEFAULT 'pending'
                        CONSTRAINT chk_order_status CHECK (status IN ('pending', 'paid', 'shipped', 'cancelled')),
    created_at  date    NOT NULL DEFAULT CURRENT_DATE
);

CREATE TABLE order_items (
    order_id         integer NOT NULL REFERENCES orders (order_id) ON DELETE CASCADE,
    product_id       integer NOT NULL REFERENCES products (product_id) ON DELETE RESTRICT,
    qty              integer NOT NULL CONSTRAINT chk_item_qty CHECK (qty > 0),
    unit_price_cents integer NOT NULL CONSTRAINT chk_item_price CHECK (unit_price_cents > 0),
    PRIMARY KEY (order_id, product_id)
);

INSERT INTO customers (name, email) VALUES ('Asha', 'asha@shop.test'), ('Bilal', 'bilal@shop.test');
INSERT INTO products (sku, name, price_cents, stock_qty) VALUES
    ('KB-1', 'Keyboard', 8500, 10),
    ('MS-2', 'Mouse', 2500, 25);

INSERT INTO orders (customer_id, status) VALUES (1, 'paid'), (2, 'pending');
INSERT INTO order_items (order_id, product_id, qty, unit_price_cents) VALUES
    (1, 1, 1, 8500),
    (1, 2, 2, 2500),
    (2, 2, 3, 2500);

-- Deleting order 2 cascades to its order_items automatically.
DELETE FROM orders WHERE order_id = 2;

SELECT o.order_id, c.name AS customer, o.status,
       SUM(oi.qty * oi.unit_price_cents) AS total_cents
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id
JOIN order_items oi ON oi.order_id = o.order_id
GROUP BY o.order_id, c.name, o.status
ORDER BY o.order_id;
""", output=r"""
 order_id | customer | status | total_cents 
----------+----------+--------+-------------
        1 | Asha     | paid   |       13500
(1 row)
""", explain=r"""
- Deleting order `2` deletes its `order_items` row automatically via `ON DELETE CASCADE`, leaving order `1` with total `13500` cents.
"""),
})

MODULE = M("Constraints and Keys", "NOT NULL, UNIQUE, CHECK, DEFAULT, primary keys, foreign keys and referential actions (CASCADE/RESTRICT/SET NULL).", [
    S("Concepts", "Constraints and referential integrity.", [L1, L2]),
    S("Practice", "Exercises on constraints and keys.", [PRACTICE]),
    S("Assessment", "Quiz and assignment for module 4.", [QUIZ, ASSIGN]),
])
