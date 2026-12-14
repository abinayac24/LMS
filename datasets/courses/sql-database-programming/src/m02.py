"""Module 2: SQL syntax, databases and tables."""

L_SYNTAX = {
    "title": "SQL Syntax: Statements, Identifiers, Literals and Comments",
    "minutes": 40,
    "body": r"""## Learning objectives

By the end of this lesson you will be able to:

- break a SQL statement into keywords, identifiers, literals, operators and punctuation,
- explain how PostgreSQL treats the case of unquoted and quoted identifiers,
- write string literals that contain quotes, including dollar-quoted strings,
- follow a consistent naming and formatting style.

## The parts of a statement

```sql
SELECT title, credits * 2 AS doubled FROM courses WHERE code = 'DB101';
```

| Token | Kind |
|---|---|
| `SELECT`, `AS`, `FROM`, `WHERE` | **keywords**: words with a fixed meaning in SQL |
| `title`, `credits`, `doubled`, `courses`, `code` | **identifiers**: names of tables, columns and other objects |
| `2`, `'DB101'` | **literals** (constants): a number and a string |
| `*`, `=` | **operators** |
| `,` `;` `(` `)` | **punctuation**: separators and the statement terminator |

Whitespace (spaces, tabs, newlines) separates tokens and is otherwise ignored, so you can and should spread a
statement over several lines.

## Keywords are case-insensitive

`select`, `SELECT` and `SeLeCt` are identical. The convention used in this course, and in most companies, is
upper-case keywords and lower-case names. Pick one style and keep it.

## Identifiers and case folding

Unquoted identifiers are **folded to lower case**. `CREATE TABLE Students` creates a table named `students`,
and `SELECT * FROM STUDENTS` finds it.

A **quoted identifier** (in double quotes) keeps its exact spelling and may contain spaces or reserved
words: `"Student List"`, `"order"`. Once you create a quoted mixed-case name you must quote it **every
time**, which is error-prone. Rules for painless names:

- use lower case letters, digits and underscores (`snake_case`): `order_items`, `created_at`,
- start with a letter, keep it under 63 characters (longer names are truncated),
- avoid reserved words such as `order`, `user`, `table`, `group` (use `orders`, `app_users`),
- prefer plural table names (`students`) and singular column names (`student_id`); the important thing is
  consistency.

Other databases differ here: MySQL uses back-ticks for quoted names and its case rules for table names depend
on the operating system; SQL Server uses square brackets `[Student List]` and is usually case-insensitive.

## String literals

Strings are enclosed in **single quotes**. To put a single quote inside, double it:

```sql
SELECT 'It''s raining';        -- It's raining
```

PostgreSQL also offers:

| Form | Example | Notes |
|---|---|---|
| standard | `'O''Brien'` | the portable form |
| escape string | `E'line1\nline2'` | backslash escapes such as `\n`, `\t` |
| dollar-quoted | `$$It's "fine"$$` or `$tag$...$tag$` | no escaping at all; used for function bodies (module 11) |

## Numeric and other literals

`42` is an integer, `3.14` and `1e3` are numeric. A typed literal puts a type name before a string:
`DATE '2026-01-31'`, or uses the PostgreSQL cast syntax `'2026-01-31'::date`. Booleans are `TRUE` and
`FALSE`, and `NULL` is the missing value.

## Operators and expressions

Arithmetic `+ - * / %`, comparison `= <> != < <= > >=`, logical `AND OR NOT`, and string concatenation
`||`. Integer division truncates: `7 / 2` is `3`, while `7 / 2.0` is `3.5000000000000000`.

## Comments and formatting

```sql
-- single-line comment
/* multi-line
   comment */
```

Format longer statements with one clause per line and indented column lists. Readable SQL is easier to
review and debug, and version-control diffs stay small when each column sits on its own line.
""",
    "code": [
        {
            "name": "Identifier case folding and quoted names",
            "source": r"""-- Unquoted names are folded to lower case.
CREATE TABLE Students (Student_ID integer, Full_Name text);
INSERT INTO STUDENTS (STUDENT_ID, FULL_NAME) VALUES (1, 'Asha Rao');

-- A quoted name keeps its case and may contain a space.
CREATE TABLE "Exam Results" ("Score" integer);
INSERT INTO "Exam Results" ("Score") VALUES (91);

SELECT student_id, full_name FROM students;
SELECT "Score" FROM "Exam Results";

-- What the catalogue actually stored:
SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'public'
ORDER BY table_name;
""",
            "output": """\
 student_id | full_name 
------------+-----------
          1 | Asha Rao
(1 row)

 Score 
-------
    91
(1 row)

  table_name  
--------------
 Exam Results
 students
(2 rows)
""",
            "explain": """- `CREATE TABLE Students` stores the name `students`, so `STUDENTS` and `students` both find it.
- `"Exam Results"` keeps the capital letters and the space; it must always be written with double quotes.
- `information_schema.tables` is a standard catalogue view listing tables; `public` is the default schema.
""",
        },
        {
            "name": "String literals and integer division",
            "source": r"""SELECT 'It''s raining'               AS doubled_quote,
       $$She said "it's fine"$$       AS dollar_quoted,
       'Data' || 'base'               AS concatenated,
       7 / 2                          AS integer_division,
       7 / 2.0                        AS numeric_division,
       7 % 2                          AS remainder;
""",
            "output": """\
 doubled_quote |    dollar_quoted     | concatenated | integer_division |  numeric_division  | remainder 
---------------+----------------------+--------------+------------------+--------------------+-----------
 It's raining  | She said "it's fine" | Database     |                3 | 3.5000000000000000 |         1
(1 row)
""",
            "explain": """- Two single quotes inside a string produce one quote.
- Inside `$$ ... $$` nothing needs escaping, which is why function bodies use it.
- `||` concatenates strings (MySQL uses `CONCAT()`, SQL Server `+`).
- `7 / 2` divides two integers and truncates to 3; making one operand numeric (`2.0`) gives a numeric result.
""",
        },
    ],
    "after": """## Common mistakes

- **Creating `"CustomerName"` with quotes** and later writing `customername`: the table or column "does not
  exist". Avoid quoted mixed-case names.
- **Using a reserved word as a name** (`CREATE TABLE user`): rename it (`app_users`).
- **Forgetting to double an apostrophe** in `'O'Brien'`: the string ends after `O` and the rest is a syntax
  error.
- **Expecting `7 / 2` to be 3.5**: integer division truncates.

## Key points

- Keywords are case-insensitive; unquoted identifiers fold to lower case; quoted identifiers are exact.
- Strings use single quotes; double an apostrophe or use dollar quoting.
- `||` concatenates; integer division truncates.
""",
    "links": [("https://www.postgresql.org/docs/16/sql-syntax-lexical.html", "Lexical Structure (PostgreSQL 16 documentation)")],
}

L_CREATE = {
    "title": "Creating Databases, Schemas and Tables",
    "minutes": 45,
    "body": r"""## Learning objectives

By the end of this lesson you will be able to:

- create and drop databases and schemas,
- create tables with columns, defaults and identity (auto-numbered) keys,
- inspect a table's structure with `\d` and `information_schema`,
- explain the search path.

## The object hierarchy

```text
cluster (one server)
 └── database           e.g. shop
      └── schema         e.g. public, sales
           └── tables, views, functions, sequences ...
```

A connection is always to **one database**. Schemas are namespaces inside it: `sales.orders` and
`archive.orders` can coexist.

## Creating a database

```sql
CREATE DATABASE shop;
CREATE DATABASE shop_test OWNER app_owner ENCODING 'UTF8' TEMPLATE template0;
DROP DATABASE shop_test;             -- permanent: all data is gone
```

`CREATE DATABASE` cannot run inside a transaction block, and you cannot drop the database you are connected
to. In psql you switch databases with `\c shop`.

## Schemas and the search path

```sql
CREATE SCHEMA sales;
CREATE TABLE sales.orders (order_id integer PRIMARY KEY);
SHOW search_path;                    -- "$user", public
SET search_path = sales, public;     -- unqualified names now look in sales first
```

An unqualified table name is looked up in the schemas listed in `search_path`, in order. New objects go into
the first schema that exists. Small projects usually use `public`; larger systems group tables by area.

## CREATE TABLE

```sql
CREATE TABLE table_name (
    column_name data_type [column constraints] [DEFAULT expression],
    ...
    [table constraints]
);
```

The most useful column options:

| Option | Meaning |
|---|---|
| `NOT NULL` | a value is required |
| `DEFAULT expr` | value used when the INSERT does not provide one |
| `PRIMARY KEY` | unique, not null identifier |
| `UNIQUE` | no duplicates |
| `GENERATED ALWAYS AS IDENTITY` | the database numbers the rows 1, 2, 3 ... |
| `REFERENCES other(col)` | foreign key |

### Identity columns

```sql
customer_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY
```

This is the SQL-standard auto-number. `ALWAYS` refuses a manual value (unless you write
`OVERRIDING SYSTEM VALUE`); `BY DEFAULT` accepts one. Older PostgreSQL code uses `serial`, which still
works but is a legacy shortcut. MySQL uses `AUTO_INCREMENT`, SQL Server `IDENTITY(1,1)`, SQLite
`INTEGER PRIMARY KEY`.

### IF NOT EXISTS

`CREATE TABLE IF NOT EXISTS t (...)` does nothing (with a notice) when the table exists. Handy in setup
scripts, but it does not check that the existing table has the same columns.

## Inspecting tables

In psql, `\d customers` shows columns, types, defaults, indexes and constraints. From SQL, the standard
`information_schema.columns` view answers the same question in a portable way, as the first example shows.
""",
    "code": [
        {
            "name": "Schema, identity column and defaults",
            "source": r"""CREATE SCHEMA sales;

CREATE TABLE sales.customers (
    customer_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name        text    NOT NULL,
    country     text    NOT NULL DEFAULT 'India',
    is_active   boolean NOT NULL DEFAULT true
);

-- customer_id, country and is_active are filled in by the database.
INSERT INTO sales.customers (name) VALUES ('Asha Rao'), ('Ben Okafor');
INSERT INTO sales.customers (name, country) VALUES ('Carla Diaz', 'Spain');

SELECT customer_id, name, country, is_active
FROM sales.customers
ORDER BY customer_id;

-- Describe the table from the standard catalogue.
SELECT column_name, data_type, is_nullable, column_default
FROM information_schema.columns
WHERE table_schema = 'sales' AND table_name = 'customers'
ORDER BY ordinal_position;
""",
            "output": """\
 customer_id |    name    | country | is_active 
-------------+------------+---------+-----------
           1 | Asha Rao   | India   | t
           2 | Ben Okafor | India   | t
           3 | Carla Diaz | Spain   | t
(3 rows)

 column_name | data_type | is_nullable | column_default 
-------------+-----------+-------------+----------------
 customer_id | integer   | NO          | 
 name        | text      | NO          | 
 country     | text      | NO          | 'India'::text
 is_active   | boolean   | NO          | true
(4 rows)
""",
            "explain": """- `CREATE SCHEMA sales` creates a namespace; the table is created as `sales.customers`.
- The identity column numbers rows 1, 2, 3 in insertion order; `DEFAULT` fills `country` and `is_active`.
- psql prints booleans as `t` and `f`.
- `information_schema.columns` lists the columns in definition order (`ordinal_position`). An identity
  column has no `column_default`; its numbering comes from an internal sequence.
""",
        },
        {
            "name": "Search path and a database created and dropped",
            "source": r"""CREATE SCHEMA hr;
CREATE TABLE hr.departments (dept_id integer PRIMARY KEY, name text NOT NULL);
INSERT INTO hr.departments VALUES (1, 'Finance'), (2, 'Research');

-- Without hr in the search path we must qualify the name.
SELECT name FROM hr.departments ORDER BY dept_id;

SET search_path = hr, public;
SELECT name FROM departments ORDER BY dept_id;     -- found through the search path

-- Databases are created at server level.
CREATE DATABASE sql101_m02_demo;
SELECT datname FROM pg_database WHERE datname = 'sql101_m02_demo';
DROP DATABASE sql101_m02_demo;
SELECT count(*) AS still_there FROM pg_database WHERE datname = 'sql101_m02_demo';
""",
            "output": """\
   name   
----------
 Finance
 Research
(2 rows)

   name   
----------
 Finance
 Research
(2 rows)

     datname     
-----------------
 sql101_m02_demo
(1 row)

 still_there 
-------------
           0
(1 row)
""",
            "explain": """- `hr.departments` is a schema-qualified name; it always works.
- After `SET search_path = hr, public`, the unqualified `departments` is found in `hr`. The setting lasts
  for the session only.
- `CREATE DATABASE` and `DROP DATABASE` work on the whole server; `pg_database` lists every database, so the
  count after dropping is 0.
""",
        },
    ],
    "after": r"""## Common mistakes

- **Creating tables in the wrong database** because psql is connected to `postgres`. Check the prompt or run
  `SELECT current_database();`.
- **Relying on `serial`** in new designs: prefer identity columns.
- **Inserting a value into a `GENERATED ALWAYS` column**: you get `cannot insert a non-DEFAULT value into
  column`. Leave it out of the column list.
- **Forgetting the schema** when the table is not in `search_path`: `relation "orders" does not exist`.

## Key points

- Server > database > schema > table. Connect to one database; use schemas as namespaces.
- `CREATE TABLE` defines columns, types, defaults and constraints; identity columns auto-number rows.
- Inspect structure with `\d` in psql or `information_schema` in SQL.
""",
    "links": [("https://www.postgresql.org/docs/16/ddl.html", "Data Definition (PostgreSQL 16 documentation)")],
}

L_ALTER = {
    "title": "Changing Table Structure with ALTER, DROP and TRUNCATE",
    "minutes": 40,
    "body": r"""## Learning objectives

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
""",
    "code": [
        {
            "name": "Evolving a table with ALTER TABLE",
            "source": r"""CREATE TABLE contacts (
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
""",
            "output": """\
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
""",
            "explain": """- Two columns are added; existing rows get `NULL` for `phone` and `'new'` for `status`.
- The text codes `'0042'` and `'0107'` are converted with `USING code::integer`, so the leading zeros
  disappear (42 and 107). A conversion like this can lose information: check before you change a type.
- `SET NOT NULL` succeeds because every row has a name.
- `information_schema` confirms the final structure.
""",
        },
        {
            "name": "DROP TABLE is refused while a foreign key depends on it",
            "source": r"""CREATE TABLE authors (author_id integer PRIMARY KEY, name text NOT NULL);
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
""",
            "output": """\
 books_left 
------------
          0
(1 row)

psql:main.sql:14: ERROR:  cannot drop table authors because other objects depend on it
DETAIL:  constraint books_author_id_fkey on table books depends on table authors
HINT:  Use DROP ... CASCADE to drop the dependent objects too.
""",
            "expect_fail": True,
            "check": "lines",
            "explain": """- `TRUNCATE books` empties the table instantly; the count is 0.
- Even with no rows left, the **constraint** `books_author_id_fkey` still depends on `authors`, so the
  default `RESTRICT` behaviour refuses the drop and the `HINT` suggests `CASCADE`.
- `DROP TABLE authors CASCADE` would succeed and silently remove the foreign key from `books`. Read the
  dependency list before choosing it.
""",
        },
    ],
    "after": """## Common mistakes

- **`ALTER COLUMN ... SET NOT NULL` on a column that has NULLs**: update those rows first.
- **Type changes that lose data** (text to integer drops leading zeros; numeric to integer rounds). Keep
  identifiers such as postcodes and phone numbers as text.
- **Reaching for `CASCADE` by reflex**: it may drop views and constraints you still need.
- **Running a big `ALTER` on a busy production table** without testing: it may lock the table for minutes.

## Key points

- `ALTER TABLE` adds, renames, retypes and drops columns while keeping data.
- `DROP` is `RESTRICT` by default; `CASCADE` removes dependants too.
- `TRUNCATE` empties a table fast; `DELETE` removes rows one by one and fires row triggers.
""",
    "links": [("https://www.postgresql.org/docs/16/dml.html", "Data Manipulation (PostgreSQL 16 documentation)")],
}

L_PRACTICE = {
    "title": "Practice: Syntax, Tables and Schema Changes",
    "minutes": 50,
    "body": r"""## Learning objectives

- Practise writing correct literals and names, creating tables and changing them.

## Beginner

**Exercise 1.** Write a `SELECT` returning the string `Don't panic` and the string `C:\temp` (as a normal
string; backslashes are ordinary characters in standard strings).

**Exercise 2.** Create a table `events` with an identity primary key `event_id`, a required `title`, and a
`city` that defaults to `'Online'`. Insert two events, one with a city and one without, and list them.

## Intermediate

**Exercise 3.** Starting from `products(id integer, name text, price text)` with prices stored as text
(`'19.99'`), convert `price` to `numeric(8,2)`, add a column `in_stock boolean NOT NULL DEFAULT true`, and
rename `name` to `product_name`. Show the rows.

## Advanced

**Exercise 4.** Create schemas `app` and `audit`, each with a table called `log` (`id integer`,
`message text`). Insert one row into each. Show that `SET search_path` changes which `log` an unqualified
query reads.

## Debugging exercise

```sql
CREATE TABLE Order (id integer, Customer Name text);
```

Explain the two problems and give a corrected statement.

## Real-world scenario

Your company's `customers` table stores `postcode integer`. Customers in some countries have postcodes with
letters (`SW1A 1AA`) and leading zeros (`01067`). Write the migration that fixes the column, and explain why
leading zeros already stored may be lost.

## Solutions

- **Debugging**: `order` is a reserved word, and `Customer Name` contains a space, so it is parsed as column
  `customer` of type `name`, followed by `text`, which is an error. Fix:
  `CREATE TABLE orders (id integer, customer_name text);`
- **Scenario**: `ALTER TABLE customers ALTER COLUMN postcode TYPE text;` (integer to text needs no `USING`).
  Values such as `1067` were stored as numbers, so the original leading zero is already gone; it must be
  restored from the source system or with a country-specific rule such as `lpad(postcode, 5, '0')` for
  five-digit German codes.
- Exercises 1 to 4: runnable solutions below.
""",
    "code": [
        {
            "name": "Solution: tricky literals",
            "source": r"""SELECT 'Don''t panic' AS phrase, 'C:\temp' AS path;
""",
            "output": "   phrase    |  path   \n-------------+---------\n Don't panic | C:\\temp\n(1 row)\n",
            "explain": "In a standard string a backslash has no special meaning; only `E'...'` strings interpret escapes.",
        },
        {
            "name": "Solution: events with identity and default",
            "source": r"""CREATE TABLE events (
    event_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    title    text NOT NULL,
    city     text NOT NULL DEFAULT 'Online'
);
INSERT INTO events (title, city) VALUES ('SQL Meetup', 'Pune');
INSERT INTO events (title) VALUES ('Database Webinar');
SELECT event_id, title, city FROM events ORDER BY event_id;
""",
            "output": """\
 event_id |      title       |  city  
----------+------------------+--------
        1 | SQL Meetup       | Pune
        2 | Database Webinar | Online
(2 rows)
""",
            "explain": "The second row omits `city`, so the default applies.",
        },
        {
            "name": "Solution: converting text prices",
            "source": r"""CREATE TABLE products (id integer PRIMARY KEY, name text, price text);
INSERT INTO products VALUES (1, 'Pen', '1.5'), (2, 'Lamp', '19.99');

ALTER TABLE products ALTER COLUMN price TYPE numeric(8,2) USING price::numeric(8,2);
ALTER TABLE products ADD COLUMN in_stock boolean NOT NULL DEFAULT true;
ALTER TABLE products RENAME COLUMN name TO product_name;

SELECT id, product_name, price, in_stock FROM products ORDER BY id;
""",
            "output": """\
 id | product_name | price | in_stock 
----+--------------+-------+----------
  1 | Pen          |  1.50 | t
  2 | Lamp         | 19.99 | t
(2 rows)
""",
            "explain": "`'1.5'` becomes `1.50` because the new type has two decimal places.",
        },
        {
            "name": "Solution: two schemas with the same table name",
            "source": r"""CREATE SCHEMA app;
CREATE SCHEMA audit;
CREATE TABLE app.log   (id integer, message text);
CREATE TABLE audit.log (id integer, message text);
INSERT INTO app.log   VALUES (1, 'user signed in');
INSERT INTO audit.log VALUES (1, 'password changed');

SET search_path = app, public;
SELECT message FROM log;

SET search_path = audit, public;
SELECT message FROM log;
""",
            "output": """\
    message     
----------------
 user signed in
(1 row)

     message      
------------------
 password changed
(1 row)
""",
            "explain": "The same unqualified name resolves to a different table depending on `search_path`.",
        },
    ],
}

L_QUIZ = {
    "title": "Quiz: SQL Syntax and Table Definition",
    "minutes": 20,
    "body": "## Learning objectives\n\n- Check your understanding of SQL syntax, CREATE, ALTER and DROP.\n",
    "quiz": [
        {"type": "mcq", "q": "You run `CREATE TABLE Products (...)`. What name is stored?",
         "options": ["Products", "products", "PRODUCTS", "it depends on the operating system"], "answer": 1,
         "explain": "Unquoted identifiers are folded to lower case in PostgreSQL."},
        {"type": "output", "q": "What is the value of `result`?", "code": "SELECT 9 / 4 AS result;", "answer": "2",
         "explain": "Both operands are integers, so the division truncates."},
        {"type": "fill", "q": "Complete the literal so it reads O'Brien: `'O__Brien'`", "answer": "'' (two single quotes)",
         "explain": "Inside a standard string, a single quote is written as two single quotes."},
        {"type": "mcq", "q": "Which definition gives a standard auto-numbered key that refuses manual values?",
         "options": ["id serial", "id integer GENERATED ALWAYS AS IDENTITY", "id integer AUTO_INCREMENT", "id integer DEFAULT 1"],
         "answer": 1, "explain": "GENERATED ALWAYS AS IDENTITY is the SQL-standard form; AUTO_INCREMENT is MySQL."},
        {"type": "truefalse", "q": "`DROP TABLE` uses CASCADE by default.", "answer": False,
         "explain": "The default is RESTRICT: a table with dependants is not dropped."},
        {"type": "multi", "q": "Which statements change an existing table's structure? (choose all)",
         "options": ["ALTER TABLE t ADD COLUMN c text", "UPDATE t SET c = 1", "ALTER TABLE t RENAME TO u", "TRUNCATE t"],
         "answer": [0, 2], "explain": "UPDATE and TRUNCATE change data, not structure."},
        {"type": "debug", "q": "This fails with `column \"email\" of relation \"users\" contains null values`. Why, and what do you do?",
         "code": "ALTER TABLE users ALTER COLUMN email SET NOT NULL;",
         "answer": "Some rows already have a NULL email. Fill or remove them (UPDATE/DELETE) before adding NOT NULL.",
         "explain": "SET NOT NULL validates every existing row."},
        {"type": "short", "q": "Give two differences between DELETE (without WHERE) and TRUNCATE.",
         "answer": "TRUNCATE is much faster on large tables and does not fire row-level DELETE triggers; it can also restart identity numbering.",
         "explain": "Both remove all rows, but TRUNCATE discards the data files instead of deleting row by row."},
        {"type": "mcq", "q": "What does `SET search_path = sales, public` change?",
         "options": ["The database you are connected to", "Where unqualified table names are looked up", "The owner of the schema", "Nothing until the server restarts"],
         "answer": 1, "explain": "search_path lists the schemas searched for unqualified names, for the current session."},
    ],
}

L_ASSIGN = {
    "title": "Assignment: Designing and Evolving a Clinic Schema",
    "minutes": 60,
    "body": """\
## Learning objectives

- Create a schema with tables, identity keys and defaults, then evolve it with ALTER TABLE.
- Migrate string columns safely to strongly typed columns using `ALTER COLUMN ... TYPE ... USING`.
- Verify resulting table metadata directly against `information_schema.columns`.

## Before you begin

Always write schema migrations as clean, repeatable scripts starting from an empty database so every `CREATE SCHEMA`, `CREATE TABLE`, and `ALTER TABLE` step executes sequentially without manual setup. Qualify every table reference with `clinic.` (or set `search_path`) and order the final patient query deterministically by `p.name`.
""",
    "assignment": {
        "title": "Clinic schema, version 1 and version 2",
        "brief": "A small clinic needs a database for doctors and patients. Write one script that builds version 1 of the schema, loads sample data, then applies a 'version 2' migration and proves the result.",
        "requirements": [
            "Create a schema `clinic` and put every table in it.",
            "Version 1: `doctors` (identity key, name, specialty defaulting to 'General Practice') and `patients` (identity key, full name, date of birth stored as text for now, doctor reference).",
            "Insert two doctors and three patients.",
            "Version 2 migration: convert date of birth to the `date` type, add `phone text`, rename `full_name` to `name`, and add `registered boolean NOT NULL DEFAULT true`.",
            "List patients with their doctor's name and specialty, sorted by patient name.",
            "Query `information_schema.columns` to show the final structure of `clinic.patients`.",
        ],
        "rubric": [
            ("Schema and version 1 tables with correct keys and defaults", 25),
            ("Sample data loads in an empty database", 15),
            ("Version 2 migration correct, including the type conversion", 30),
            ("Report joins patients and doctors with deterministic order", 20),
            ("Readable formatting and comments", 10),
        ],
        "hints": [
            "Text dates in ISO format (`'2001-07-15'`) convert with `USING date_of_birth::date`.",
            "Remember to qualify names with `clinic.` or set the search path.",
        ],
        "solution": {
            "name": "Reference solution: clinic schema migration",
            "source": r"""-- Version 1
CREATE SCHEMA clinic;

CREATE TABLE clinic.doctors (
    doctor_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name      text NOT NULL,
    specialty text NOT NULL DEFAULT 'General Practice'
);

CREATE TABLE clinic.patients (
    patient_id    integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    full_name     text NOT NULL,
    date_of_birth text,
    doctor_id     integer REFERENCES clinic.doctors (doctor_id)
);

INSERT INTO clinic.doctors (name) VALUES ('Dr. Mensah');
INSERT INTO clinic.doctors (name, specialty) VALUES ('Dr. Iyer', 'Paediatrics');

INSERT INTO clinic.patients (full_name, date_of_birth, doctor_id) VALUES
    ('Rosa Lima',    '1990-02-11', 1),
    ('Kofi Boateng', '2015-09-30', 2),
    ('Anna Novak',   '1978-12-05', 1);

-- Version 2 migration
ALTER TABLE clinic.patients ALTER COLUMN date_of_birth TYPE date USING date_of_birth::date;
ALTER TABLE clinic.patients ADD COLUMN phone text;
ALTER TABLE clinic.patients RENAME COLUMN full_name TO name;
ALTER TABLE clinic.patients ADD COLUMN registered boolean NOT NULL DEFAULT true;

-- Report
SELECT p.name AS patient, p.date_of_birth, d.name AS doctor, d.specialty
FROM clinic.patients p
JOIN clinic.doctors d ON d.doctor_id = p.doctor_id
ORDER BY p.name;

-- Final structure
SELECT column_name, data_type, is_nullable
FROM information_schema.columns
WHERE table_schema = 'clinic' AND table_name = 'patients'
ORDER BY ordinal_position;
""",
            "output": """\
   patient    | date_of_birth |   doctor   |    specialty     
--------------+---------------+------------+------------------
 Anna Novak   | 1978-12-05    | Dr. Mensah | General Practice
 Kofi Boateng | 2015-09-30    | Dr. Iyer   | Paediatrics
 Rosa Lima    | 1990-02-11    | Dr. Mensah | General Practice
(3 rows)

  column_name  | data_type | is_nullable 
---------------+-----------+-------------
 patient_id    | integer   | NO
 name          | text      | NO
 date_of_birth | date      | YES
 doctor_id     | integer   | YES
 phone         | text      | YES
 registered    | boolean   | NO
(6 rows)
""",
            "explain": "Dates print in ISO format (`YYYY-MM-DD`), the PostgreSQL default `DateStyle`.",
        },
    },
}

MODULE = {
    "title": "SQL Syntax, Databases and Tables",
    "description": "The building blocks of SQL statements, creating databases, schemas and tables, and changing table structure safely.",
    "sections": [
        {"title": "Concepts", "description": "Lexical rules, CREATE and ALTER.", "lessons": [L_SYNTAX, L_CREATE, L_ALTER]},
        {"title": "Practice", "description": "Exercises on syntax and table definition.", "lessons": [L_PRACTICE]},
        {"title": "Assessment", "description": "Quiz and assignment for module 2.", "lessons": [L_QUIZ, L_ASSIGN]},
    ],
}
