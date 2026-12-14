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

#### Example: Foreign keys with CASCADE and SET NULL

```sql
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
```

Expected output:

```text
 emp_id | name  | dept_id 
--------+-------+---------
     10 | Asha  |       1
     11 | Bilal |        
(2 rows)

 proj_id | dept_id |  title   
---------+---------+----------
     100 |       1 | Core API
(1 row)
```

- Deleting department `2` (`TempOps`) sets Bilal's `dept_id` to `NULL` (`ON DELETE SET NULL`) while deleting project `101` (`ON DELETE CASCADE`).
