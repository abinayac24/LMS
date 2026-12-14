## Learning objectives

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

#### Example: Solution: tricky literals

```sql
SELECT 'Don''t panic' AS phrase, 'C:\temp' AS path;
```

Expected output:

```text
   phrase    |  path   
-------------+---------
 Don't panic | C:\temp
(1 row)
```

In a standard string a backslash has no special meaning; only `E'...'` strings interpret escapes.

#### Example: Solution: events with identity and default

```sql
CREATE TABLE events (
    event_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    title    text NOT NULL,
    city     text NOT NULL DEFAULT 'Online'
);
INSERT INTO events (title, city) VALUES ('SQL Meetup', 'Pune');
INSERT INTO events (title) VALUES ('Database Webinar');
SELECT event_id, title, city FROM events ORDER BY event_id;
```

Expected output:

```text
 event_id |      title       |  city  
----------+------------------+--------
        1 | SQL Meetup       | Pune
        2 | Database Webinar | Online
(2 rows)
```

The second row omits `city`, so the default applies.

#### Example: Solution: converting text prices

```sql
CREATE TABLE products (id integer PRIMARY KEY, name text, price text);
INSERT INTO products VALUES (1, 'Pen', '1.5'), (2, 'Lamp', '19.99');

ALTER TABLE products ALTER COLUMN price TYPE numeric(8,2) USING price::numeric(8,2);
ALTER TABLE products ADD COLUMN in_stock boolean NOT NULL DEFAULT true;
ALTER TABLE products RENAME COLUMN name TO product_name;

SELECT id, product_name, price, in_stock FROM products ORDER BY id;
```

Expected output:

```text
 id | product_name | price | in_stock 
----+--------------+-------+----------
  1 | Pen          |  1.50 | t
  2 | Lamp         | 19.99 | t
(2 rows)
```

`'1.5'` becomes `1.50` because the new type has two decimal places.

#### Example: Solution: two schemas with the same table name

```sql
CREATE SCHEMA app;
CREATE SCHEMA audit;
CREATE TABLE app.log   (id integer, message text);
CREATE TABLE audit.log (id integer, message text);
INSERT INTO app.log   VALUES (1, 'user signed in');
INSERT INTO audit.log VALUES (1, 'password changed');

SET search_path = app, public;
SELECT message FROM log;

SET search_path = audit, public;
SELECT message FROM log;
```

Expected output:

```text
    message     
----------------
 user signed in
(1 row)

     message      
------------------
 password changed
(1 row)
```

The same unqualified name resolves to a different table depending on `search_path`.
