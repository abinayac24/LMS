## Learning objectives

By the end of this lesson you will be able to:

- add, rename and drop columns and change a column's type or default,
- rename and drop tables, understanding `CASCADE` and `RESTRICT`,
- remove all rows quickly with `TRUNCATE`,
- plan structure changes safely on a database that already holds data.

## Why structures change

Requirements change: a shop starts storing phone numbers, a column needs a larger type, a table gets a
better name. `ALTER TABLE` changes the definition while keeping the data.

## ALTER TABLE actions

| Goal | Statement |
|---|---|
| add a column | `ALTER TABLE t ADD COLUMN phone text;` |
| add with default | `ALTER TABLE t ADD COLUMN status text NOT NULL DEFAULT 'new';` |
| rename a column | `ALTER TABLE t RENAME COLUMN phone TO mobile;` |
| change type | `ALTER TABLE t ALTER COLUMN price TYPE numeric(10,2);` |
| change type with conversion | `ALTER TABLE t ALTER COLUMN code TYPE integer USING code::integer;` |
| set / drop default | `ALTER TABLE t ALTER COLUMN qty SET DEFAULT 1;` / `DROP DEFAULT` |
| set / drop NOT NULL | `ALTER TABLE t ALTER COLUMN email SET NOT NULL;` |
| drop a column | `ALTER TABLE t DROP COLUMN fax;` |
| rename the table | `ALTER TABLE t RENAME TO customers;` |

Notes:

- Adding a column with a constant `DEFAULT` is instant in PostgreSQL 11+, even on huge tables: existing rows
  read the default without being rewritten.
- `SET NOT NULL` checks every existing row and fails if any value is NULL. Fill the gaps first.
- Changing a type rewrites the table and fails if a value cannot be converted; `USING` tells PostgreSQL how to
  convert.

## Dropping tables

```sql
DROP TABLE t;                -- error if t does not exist
DROP TABLE IF EXISTS t;      -- no error, just a notice
DROP TABLE t CASCADE;        -- also drops objects that depend on t (views, foreign keys)
```

The default is `RESTRICT`: PostgreSQL refuses to drop a table that other objects depend on, which protects
you from accidental damage. Use `CASCADE` only when you have read what it will remove.

## TRUNCATE versus DELETE

| | `DELETE FROM t;` | `TRUNCATE t;` |
|---|---|---|
| removes | every row (or those matching `WHERE`) | every row |
| speed on big tables | slow: row by row | very fast: discards the data files |
| row-level triggers | fire | do not fire |
| identity numbering | continues | can restart with `RESTART IDENTITY` |
| inside a transaction | can be rolled back | can also be rolled back in PostgreSQL |

## Altering live databases

On a production database, structure changes are made through **migrations**: numbered scripts kept in
version control and applied in order (tools such as Flyway, Liquibase or a framework's migration system).
Test a migration on a copy of the data first, and remember that some changes lock the table while they run.

#### Example: Evolving a table with ALTER TABLE

```sql
CREATE TABLE contacts (
    id   integer PRIMARY KEY,
    name text,
    code text
);
INSERT INTO contacts VALUES (1, 'Asha', '0042'), (2, 'Ben', '0107');

ALTER TABLE contacts ADD COLUMN phone text;
ALTER TABLE contacts ADD COLUMN status text NOT NULL DEFAULT 'new';
ALTER TABLE contacts RENAME COLUMN name TO full_name;
ALTER TABLE contacts ALTER COLUMN code TYPE integer USING code::integer;
ALTER TABLE contacts ALTER COLUMN full_name SET NOT NULL;
ALTER TABLE contacts RENAME TO customers;

UPDATE customers SET phone = '+44 20 7946 0000' WHERE id = 1;

SELECT id, full_name, code, phone, status
FROM customers
ORDER BY id;

SELECT column_name, data_type, is_nullable
FROM information_schema.columns
WHERE table_name = 'customers'
ORDER BY ordinal_position;
```

Expected output:

```text
 id | full_name | code |      phone       | status 
----+-----------+------+------------------+--------
  1 | Asha      |   42 | +44 20 7946 0000 | new
  2 | Ben       |  107 |                  | new
(2 rows)

 column_name | data_type | is_nullable 
-------------+-----------+-------------
 id          | integer   | NO
 full_name   | text      | NO
 code        | integer   | YES
 phone       | text      | YES
 status      | text      | NO
(5 rows)
```

- Two columns are added; existing rows get `NULL` for `phone` and `'new'` for `status`.
- The text codes `'0042'` and `'0107'` are converted with `USING code::integer`, so the leading zeros
  disappear (42 and 107). A conversion like this can lose information: check before you change a type.
- `SET NOT NULL` succeeds because every row has a name.
- `information_schema` confirms the final structure.

#### Example: DROP TABLE is refused while a foreign key depends on it

```sql
CREATE TABLE authors (author_id integer PRIMARY KEY, name text NOT NULL);
CREATE TABLE books (
    book_id   integer PRIMARY KEY,
    title     text NOT NULL,
    author_id integer REFERENCES authors (author_id)
);
INSERT INTO authors VALUES (1, 'Chinua Achebe');
INSERT INTO books VALUES (1, 'Things Fall Apart', 1);

TRUNCATE books;
SELECT count(*) AS books_left FROM books;

-- books still has a foreign key pointing at authors.
DROP TABLE authors;
```

Expected output:

```text
 books_left 
------------
          0
(1 row)

psql:/w/m02-l03-c2/main.sql:14: ERROR:  cannot drop table authors because other objects depend on it
DETAIL:  constraint books_author_id_fkey on table books depends on table authors
HINT:  Use DROP ... CASCADE to drop the dependent objects too.
```

- `TRUNCATE books` empties the table instantly; the count is 0.
- Even with no rows left, the **constraint** `books_author_id_fkey` still depends on `authors`, so the
  default `RESTRICT` behaviour refuses the drop and the `HINT` suggests `CASCADE`.
- `DROP TABLE authors CASCADE` would succeed and silently remove the foreign key from `books`. Read the
  dependency list before choosing it.

## Common mistakes

- **`ALTER COLUMN ... SET NOT NULL` on a column that has NULLs**: update those rows first.
- **Type changes that lose data** (text to integer drops leading zeros; numeric to integer rounds). Keep
  identifiers such as postcodes and phone numbers as text.
- **Reaching for `CASCADE` by reflex**: it may drop views and constraints you still need.
- **Running a big `ALTER` on a busy production table** without testing: it may lock the table for minutes.

## Key points

- `ALTER TABLE` adds, renames, retypes and drops columns while keeping data.
- `DROP` is `RESTRICT` by default; `CASCADE` removes dependants too.
- `TRUNCATE` empties a table fast; `DELETE` removes rows one by one and fires row triggers.
