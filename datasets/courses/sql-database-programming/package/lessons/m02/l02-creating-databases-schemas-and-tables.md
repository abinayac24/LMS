## Learning objectives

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

#### Example: Schema, identity column and defaults

```sql
CREATE SCHEMA sales;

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
```

Expected output:

```text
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
```

- `CREATE SCHEMA sales` creates a namespace; the table is created as `sales.customers`.
- The identity column numbers rows 1, 2, 3 in insertion order; `DEFAULT` fills `country` and `is_active`.
- psql prints booleans as `t` and `f`.
- `information_schema.columns` lists the columns in definition order (`ordinal_position`). An identity
  column has no `column_default`; its numbering comes from an internal sequence.

#### Example: Search path and a database created and dropped

```sql
CREATE SCHEMA hr;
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
```

Expected output:

```text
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
```

- `hr.departments` is a schema-qualified name; it always works.
- After `SET search_path = hr, public`, the unqualified `departments` is found in `hr`. The setting lasts
  for the session only.
- `CREATE DATABASE` and `DROP DATABASE` work on the whole server; `pg_database` lists every database, so the
  count after dropping is 0.

## Common mistakes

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
