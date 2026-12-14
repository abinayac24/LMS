"""Module 3: Data types."""

L_NUM_TEXT = {
    "title": "Numeric, Text and Boolean Types",
    "minutes": 45,
    "body": r"""## Learning objectives

By the end of this lesson you will be able to:

- choose between `smallint`, `integer`, `bigint`, `numeric` and floating-point types,
- explain why money must never be stored in `real` or `double precision`,
- choose between `text`, `varchar(n)` and `char(n)`,
- use the `boolean` type and its three-valued logic.

## Why types matter

The data type of a column decides which values are allowed, how much space they take, how they sort and
compare, and which operations are possible. `'10' < '9'` is true for **text** (character by character),
while `10 < 9` is false for **integers**. Choosing the right type is the first line of data quality.

## Integer types

| Type | Bytes | Range | Typical use |
|---|---|---|---|
| `smallint` | 2 | -32 768 to 32 767 | small counters, ratings |
| `integer` (`int`) | 4 | about ±2.1 billion | most ids and counts |
| `bigint` | 8 | about ±9.2 × 10^18 | ids of very large tables, byte counts |

An out-of-range value is an error, never a silent wrap-around. Use `bigint` for keys of tables that may
grow past two billion rows (event logs, clicks).

## Exact decimals: numeric

`numeric(p, s)` (also `decimal`) stores **exact** decimal numbers: `p` total digits, `s` after the decimal
point. `numeric(10,2)` holds up to 99 999 999.99. Values are rounded to the scale on input. Arithmetic is
exact, which is what accounting needs.

## Floating point: real and double precision

`real` (4 bytes, about 6 significant digits) and `double precision` (8 bytes, about 15 digits) are binary
floating-point numbers, fast and suitable for measurements and scientific data, but many decimal fractions
cannot be represented exactly. `0.1 + 0.2` in floating point is not exactly `0.3`. **Never use them for
money.**

## Character types

| Type | Behaviour |
|---|---|
| `text` | any length; the usual choice in PostgreSQL |
| `varchar(n)` | at most `n` characters; longer values are an error |
| `char(n)` | fixed length, padded with spaces; rarely useful |

In PostgreSQL `text` and `varchar` perform identically; use `varchar(n)` (or a `CHECK` constraint) only when
a maximum length is a real business rule, such as a two-letter country code. In MySQL and SQL Server
`varchar(n)` is the common choice and `text` types have restrictions; in SQL Server use `nvarchar` for
Unicode.

## Boolean

`boolean` holds `true`, `false` or `NULL` (unknown). Input accepts `true/false`, `'yes'/'no'`,
`'on'/'off'`, `'1'/'0'`, `'t'/'f'`. psql displays `t` and `f`. Because of NULL, SQL logic has **three
values**:

| a | b | a AND b | a OR b |
|---|---|---|---|
| true | NULL | NULL | true |
| false | NULL | false | NULL |

MySQL's `BOOLEAN` is really a tiny integer; SQL Server uses `bit`.
""",
    "code": [
        {
            "name": "Exact numeric versus floating point",
            "source": r"""SELECT 0.1::numeric + 0.2::numeric                   AS numeric_sum,
       (0.1::numeric + 0.2::numeric) = 0.3           AS numeric_equal,
       0.1::double precision + 0.2::double precision = 0.3::double precision AS float_equal;

CREATE TABLE prices (item text, amount numeric(8,2), weight_kg real);
INSERT INTO prices VALUES ('Tea', 3.456, 0.25), ('Rice', 12, 5);
SELECT item, amount, weight_kg, amount * 3 AS three_items
FROM prices
ORDER BY item;
""",
            "output": """\
 numeric_sum | numeric_equal | float_equal 
-------------+---------------+-------------
         0.3 | t             | f
(1 row)

 item | amount | weight_kg | three_items 
------+--------+-----------+-------------
 Rice |  12.00 |         5 |       36.00
 Tea  |   3.46 |      0.25 |       10.38
(2 rows)
""",
            "explain": """- With `numeric`, `0.1 + 0.2` is exactly `0.3`, so the comparison is true (`t`).
- With `double precision` the same sum is 0.30000000000000004, so the comparison is false (`f`).
- `3.456` was rounded to `3.46` when stored in `numeric(8,2)`; `12` is shown as `12.00`.
- `real` is fine for a weight measurement, where a tiny binary rounding error does not matter.
""",
        },
        {
            "name": "Text comparison, lengths and booleans",
            "source": r"""SELECT '10' < '9'               AS text_compare,
       10 < 9                   AS number_compare,
       length('héllo')          AS characters,
       octet_length('héllo')    AS bytes,
       'ab'::char(4) || '|'     AS char_padding,
       true AND NULL            AS and_null,
       true OR NULL             AS or_null;

CREATE TABLE flags (name text, enabled boolean);
INSERT INTO flags VALUES ('dark_mode', 'yes'), ('beta', 'off'), ('legacy', NULL);
SELECT name, enabled FROM flags WHERE enabled ORDER BY name;
SELECT name FROM flags WHERE enabled IS NOT TRUE ORDER BY name;
""",
            "output": """\
 text_compare | number_compare | characters | bytes | char_padding | and_null | or_null 
--------------+----------------+------------+-------+--------------+----------+---------
 t            | f              |          5 |     6 | ab|          |          | t
(1 row)

   name    | enabled 
-----------+---------
 dark_mode | t
(1 row)

  name  
--------
 beta
 legacy
(2 rows)
""",
            "explain": """- Text compares character by character: `'1'` sorts before `'9'`, so `'10' < '9'` is true.
- `length` counts characters (5) while `octet_length` counts UTF-8 bytes (6, because `é` takes two).
- Casting to `char(4)` pads with spaces, but trailing spaces of `char` are removed when it is converted to
  text for `||`, so the result is `ab|`. This surprising behaviour is one reason to avoid `char(n)`.
- `true AND NULL` is NULL (shown as an empty cell); `true OR NULL` is true.
- `WHERE enabled` keeps only true rows. `IS NOT TRUE` returns false **and** NULL rows.
""",
        },
    ],
    "after": """## Common mistakes

- **Money in `real`/`double precision`**: totals drift by fractions of a cent. Use `numeric(12,2)` or store
  integer cents.
- **Numbers stored as text** (`'10' < '9'`): sorting and arithmetic go wrong. Store numbers as numbers.
- **Phone numbers and postcodes stored as numbers**: they lose leading zeros and `+`. They are identifiers,
  so store them as text.
- **Forgetting NULL in boolean tests**: `WHERE NOT enabled` skips NULL rows.

## Key points

- Integers for counts and ids, `numeric` for exact decimals, floating point for measurements.
- `text` is the default string type in PostgreSQL; `varchar(n)` only when length is a real rule.
- Boolean logic in SQL has three values: true, false and NULL.
""",
    "links": [
        ("https://www.postgresql.org/docs/16/datatype.html", "Data Types (PostgreSQL 16 documentation)"),
        ("https://www.postgresql.org/docs/16/datatype-numeric.html", "Numeric Types (PostgreSQL 16 documentation)"),
    ],
}

L_DATES = {
    "title": "Dates, Times, Time Zones and Intervals",
    "minutes": 45,
    "body": r"""## Learning objectives

By the end of this lesson you will be able to:

- choose between `date`, `time`, `timestamp` and `timestamptz`,
- do date arithmetic with integers and intervals,
- extract parts of a date and truncate timestamps for reporting,
- format dates as text with `to_char`.

## The date and time types

| Type | Stores | Example literal |
|---|---|---|
| `date` | a calendar day | `DATE '2026-03-15'` |
| `time` | a time of day | `TIME '14:30:00'` |
| `timestamp` | date and time, **no** time zone | `TIMESTAMP '2026-03-15 14:30'` |
| `timestamptz` | an absolute moment in time | `TIMESTAMPTZ '2026-03-15 14:30+05:30'` |
| `interval` | a duration | `INTERVAL '2 days 3 hours'` |

Always write dates in ISO format `YYYY-MM-DD`; it is unambiguous and is what PostgreSQL prints by default.

## timestamp or timestamptz?

`timestamptz` ("timestamp with time zone") converts the input to UTC for storage and displays it in the
session's `TimeZone`. It records **when something happened**, wherever the user was. `timestamp` ("without
time zone") stores the clock reading as typed and is right for "wall-clock" values such as "the shop opens
at 09:00 local time". For events (orders, log-ins, payments) use `timestamptz`.

## Current date and time

`current_date`, `now()` (= `current_timestamp`) and `localtimestamp` return the current moment. `now()`
returns the **start time of the transaction**, so every row inserted in one transaction gets the same value.
The examples in this course use fixed literals instead, so their output never changes.

## Date arithmetic

| Expression | Result type | Meaning |
|---|---|---|
| `date + integer` | date | add days |
| `date - date` | integer | days between |
| `timestamp + interval` | timestamp | add a duration |
| `age(ts2, ts1)` | interval | difference in years, months, days |

Adding `INTERVAL '1 month'` to January 31 gives the last day of February: PostgreSQL clamps to the month's
end.

## Extracting and truncating

- `extract(year FROM d)`, `extract(dow FROM d)` (0 = Sunday), `extract(epoch FROM ts)`.
- `date_trunc('month', ts)` cuts a timestamp down to the start of its month; ideal for monthly reports.
- `to_char(d, 'DD Mon YYYY')` formats a value as text; `to_date('15/03/2026', 'DD/MM/YYYY')` parses one.

Other databases: MySQL has `DATETIME` and `TIMESTAMP` with different time-zone behaviour and uses
`DATE_ADD()`/`DATEDIFF()`; SQL Server uses `datetime2`, `datetimeoffset`, `DATEADD()` and `DATEDIFF()`;
SQLite stores dates as text or numbers and uses `date()` functions.
""",
    "code": [
        {
            "name": "Date arithmetic, extract and to_char",
            "source": r"""SELECT DATE '2026-03-15' + 30                         AS plus_30_days,
       DATE '2026-12-25' - DATE '2026-03-15'           AS days_until,
       DATE '2026-01-31' + INTERVAL '1 month'          AS month_later,
       extract(year FROM DATE '2026-03-15')            AS yr,
       extract(dow  FROM DATE '2026-03-15')            AS day_of_week,
       to_char(DATE '2026-03-15', 'Dy DD Mon YYYY')    AS formatted;

SELECT age(DATE '2026-03-15', DATE '2001-07-20')       AS age_interval,
       extract(year FROM age(DATE '2026-03-15', DATE '2001-07-20')) AS age_years,
       to_date('15/03/2026', 'DD/MM/YYYY')             AS parsed;
""",
            "output": """\
 plus_30_days | days_until |     month_later     |  yr  | day_of_week |    formatted    
--------------+------------+---------------------+------+-------------+-----------------
 2026-04-14   |        285 | 2026-02-28 00:00:00 | 2026 |           0 | Sun 15 Mar 2026
(1 row)

      age_interval       | age_years |   parsed   
-------------------------+-----------+------------
 24 years 7 mons 26 days |        24 | 2026-03-15
(1 row)
""",
            "explain": """- `date + 30` adds days; `date - date` returns a plain integer number of days.
- Adding an interval to a date produces a `timestamp`, so the time `00:00:00` appears. January 31 plus
  one month is clamped to February 28 (2026 is not a leap year).
- `dow` is 0 for Sunday; 15 March 2026 is a Sunday.
- `to_char` patterns: `Dy` short day name, `DD` day, `Mon` short month, `YYYY` year.
- `age` returns years, months and days; extracting `year` gives a person's age in whole years.
- `to_date` parses text in a stated format, which avoids ambiguity between day-first and month-first input.
""",
        },
        {
            "name": "timestamptz across time zones and monthly truncation",
            "source": r"""SET TIME ZONE 'UTC';

CREATE TABLE logins (user_name text, at timestamptz);
INSERT INTO logins VALUES
    ('asha', '2026-03-15 09:00:00+05:30'),
    ('ben',  '2026-03-15 09:00:00+00'),
    ('carl', '2026-04-02 18:45:00-04');

SELECT user_name, at FROM logins ORDER BY at;

SET TIME ZONE 'Asia/Kolkata';
SELECT user_name, at FROM logins ORDER BY at;

SET TIME ZONE 'UTC';
SELECT date_trunc('month', at) AS month, count(*) AS logins
FROM logins
GROUP BY date_trunc('month', at)
ORDER BY month;
""",
            "output": """\
 user_name |           at           
-----------+------------------------
 asha      | 2026-03-15 03:30:00+00
 ben       | 2026-03-15 09:00:00+00
 carl      | 2026-04-02 22:45:00+00
(3 rows)

 user_name |            at             
-----------+---------------------------
 asha      | 2026-03-15 09:00:00+05:30
 ben       | 2026-03-15 14:30:00+05:30
 carl      | 2026-04-03 04:15:00+05:30
(3 rows)

         month          | logins 
------------------------+--------
 2026-03-01 00:00:00+00 |      2
 2026-04-01 00:00:00+00 |      1
(2 rows)
""",
            "explain": """- The three inputs carry different offsets; PostgreSQL stores the absolute moment.
- In UTC, Asha's 09:00 India time is 03:30, so she logged in before Ben.
- Changing the session time zone changes only the **display**: the same moments are shown with `+05:30`.
- `date_trunc('month', at)` maps every moment to the first instant of its month, so `GROUP BY` counts logins
  per month (grouping is covered in module 7).
""",
        },
    ],
    "after": """## Common mistakes

- **Ambiguous input** such as `'03/04/2026'`: is it 3 April or 4 March? Use ISO dates or `to_date` with a
  format.
- **Using `timestamp` for events** from users in several countries: the moment is ambiguous. Use
  `timestamptz`.
- **Comparing a timestamp column with a date** to find "all of 15 March": `at = '2026-03-15'` matches only
  midnight. Use a range: `at >= '2026-03-15' AND at < '2026-03-16'`.
- **Storing dates as text**: sorting and arithmetic break and invalid dates (`'2026-02-30'`) get in.

## Key points

- `date` for days, `timestamptz` for events, `interval` for durations.
- `date - date` gives days; `date_trunc` and `extract` power time-based reports.
- The session `TimeZone` changes how `timestamptz` is displayed, not what is stored.
""",
    "links": [("https://www.postgresql.org/docs/16/functions-datetime.html", "Date/Time Functions and Operators (PostgreSQL 16 documentation)")],
}

L_OTHER = {
    "title": "Casting, Enumerations, Arrays, JSON and Choosing Types",
    "minutes": 45,
    "body": r"""## Learning objectives

By the end of this lesson you will be able to:

- convert values between types with `CAST` and `::`,
- define an enumerated type,
- store and query arrays and `jsonb` documents at a basic level,
- choose a suitable type for typical columns.

## Casting

```sql
CAST('42' AS integer)     -- SQL standard
'42'::integer             -- PostgreSQL shorthand
```

A cast fails with an error if the value cannot be converted (`'abc'::integer`). Casting numeric to integer
**rounds** (`2.5::integer` is 3), and casting text to a `varchar(n)` that is too short truncates silently
for an explicit cast, while an insert into such a column is an error.

## Enumerated types

```sql
CREATE TYPE order_status AS ENUM ('new', 'paid', 'shipped', 'cancelled');
```

An enum column accepts only the listed values and sorts them in the listed order (not alphabetically). Adding
a value later is easy (`ALTER TYPE ... ADD VALUE`), removing one is not. A lookup table with a foreign key
is the more flexible alternative when values change often (module 4).

## Arrays

Any type can be an array: `text[]`, `integer[]`. Arrays are handy for small lists that you never query
individually (tags on a blog post). If you need to join, count or constrain the elements, use a separate
table instead (normalisation, module 13).

| Expression | Meaning |
|---|---|
| `ARRAY['a','b']` or `'{a,b}'` | an array literal |
| `tags[1]` | first element (arrays are 1-based) |
| `'sql' = ANY (tags)` | does the array contain the value |
| `array_length(tags, 1)` | number of elements |
| `unnest(tags)` | one row per element |

## JSON and jsonb

`jsonb` stores JSON documents in a binary, indexable form (`json` stores the raw text). Useful for flexible,
optional attributes such as product specifications.

| Operator | Meaning |
|---|---|
| `doc -> 'key'` | value as jsonb |
| `doc ->> 'key'` | value as text |
| `doc #>> '{a,b}'` | nested value as text |
| `doc ? 'key'` | does the key exist |
| `doc @> '{"k": "v"}'` | does the document contain this |

Keep core attributes (price, name, foreign keys) in real columns, where types and constraints protect them.

## Other useful types

`uuid` (128-bit identifiers, generated by `gen_random_uuid()`), `bytea` (binary data), `inet`/`cidr`
(IP addresses), range types such as `daterange`.

## Choosing types: a cheat sheet

| Column | Good type |
|---|---|
| surrogate key | `integer`/`bigint GENERATED ALWAYS AS IDENTITY` |
| name, email, address | `text` |
| price, salary | `numeric(12,2)` |
| quantity | `integer` |
| percentage | `numeric(5,2)` |
| birth date | `date` |
| created at / paid at | `timestamptz` |
| duration | `interval` |
| yes/no flag | `boolean` |
| fixed list of states | enum or lookup table |
| phone, postcode, ISBN | `text` (with a `CHECK` on the format) |
""",
    "code": [
        {
            "name": "Casting and an enumerated type",
            "source": r"""SELECT CAST('42' AS integer) + 1   AS cast_standard,
       '3.7'::numeric::integer      AS rounded,
       '2026-05-01'::date           AS a_date,
       123::text || ' items'        AS number_as_text;

CREATE TYPE order_status AS ENUM ('new', 'paid', 'shipped', 'cancelled');
CREATE TABLE orders (order_id integer PRIMARY KEY, status order_status NOT NULL);
INSERT INTO orders VALUES (1, 'shipped'), (2, 'new'), (3, 'paid'), (4, 'cancelled');

-- Enums sort in declaration order, not alphabetically.
SELECT order_id, status FROM orders ORDER BY status;

SELECT order_id FROM orders WHERE status > 'paid' ORDER BY order_id;
""",
            "output": """\
 cast_standard | rounded |   a_date   | number_as_text 
---------------+---------+------------+----------------
            43 |       4 | 2026-05-01 | 123 items
(1 row)

 order_id |  status   
----------+-----------
        2 | new
        3 | paid
        1 | shipped
        4 | cancelled
(4 rows)

 order_id 
----------
        1
        4
(2 rows)
""",
            "explain": """- `CAST(x AS type)` and `x::type` are equivalent; casts can be chained (`'3.7'::numeric::integer` rounds to 4).
- Sorting by an enum follows the order of the `CREATE TYPE` list: new, paid, shipped, cancelled.
- Comparisons follow the same order, so `status > 'paid'` means shipped or cancelled.
""",
        },
        {
            "name": "Arrays and jsonb documents",
            "source": r"""CREATE TABLE articles (
    article_id integer PRIMARY KEY,
    title      text NOT NULL,
    tags       text[] NOT NULL DEFAULT '{}',
    meta       jsonb
);

INSERT INTO articles VALUES
    (1, 'Intro to SQL',  ARRAY['sql', 'beginner'], '{"words": 1200, "author": {"name": "Asha"}}'),
    (2, 'Indexing',      '{sql,performance}',      '{"words": 2400, "author": {"name": "Ben"}, "draft": true}'),
    (3, 'Python basics', '{python}',               '{"words": 900}');

SELECT title, tags[1] AS first_tag, array_length(tags, 1) AS n_tags
FROM articles
WHERE 'sql' = ANY (tags)
ORDER BY article_id;

SELECT title,
       (meta ->> 'words')::integer       AS words,
       meta #>> '{author,name}'          AS author,
       meta ? 'draft'                    AS has_draft_flag
FROM articles
ORDER BY article_id;

SELECT article_id, unnest(tags) AS tag
FROM articles
ORDER BY article_id, tag;
""",
            "output": """\
    title     | first_tag | n_tags 
--------------+-----------+--------
 Intro to SQL | sql       |      2
 Indexing     | sql       |      2
(2 rows)

     title     | words | author | has_draft_flag 
---------------+-------+--------+----------------
 Intro to SQL  |  1200 | Asha   | f
 Indexing      |  2400 | Ben    | t
 Python basics |   900 |        | f
(3 rows)

 article_id |     tag     
------------+-------------
          1 | beginner
          1 | sql
          2 | performance
          2 | sql
          3 | python
(5 rows)
""",
            "explain": """- An array literal can be written as `ARRAY[...]` or as a string `'{...}'`.
- `'sql' = ANY (tags)` keeps articles whose array contains `sql`; `tags[1]` is the first element.
- `->>` returns a JSON value as text, which is then cast to integer; `#>>` follows a path into nested objects.
  A missing key yields NULL (article 3 has no author).
- `?` tests whether a top-level key exists.
- `unnest` turns each array element into its own row, which is useful for counting tags.
""",
        },
        {
            "name": "Value too long for a varchar column",
            "source": r"""CREATE TABLE countries (code varchar(2) PRIMARY KEY, name text NOT NULL);
INSERT INTO countries VALUES ('IN', 'India'), ('NG', 'Nigeria');
SELECT code, name FROM countries ORDER BY code;

INSERT INTO countries VALUES ('GBR', 'United Kingdom');
""",
            "output": """\
 code |  name   
------+---------
 IN   | India
 NG   | Nigeria
(2 rows)

psql:/w/m03-l03-c3/main.sql:5: ERROR:  value too long for type character varying(2)
""",
            "expect_fail": True,
            "check": "lines",
            "explain": """- `varchar(2)` enforces a maximum length of two characters, a real rule for ISO country codes.
- The three-letter code is rejected with `value too long for type character varying(2)`; nothing is
  truncated silently on insert.
""",
        },
    ],
    "after": """## Common mistakes

- **Putting everything in `jsonb`** to avoid designing tables: you lose types, constraints and simple joins.
- **Arrays of foreign keys** (`course_ids integer[]`): the database cannot enforce them. Use a junction
  table.
- **Relying on implicit casts** between text and numbers; cast explicitly and validate input.
- **Forgetting that arrays are 1-based** in PostgreSQL.

## Key points

- Cast with `CAST(x AS t)` or `x::t`; invalid casts are errors.
- Enums give a fixed, ordered list of values.
- Arrays and `jsonb` are useful for small or flexible data, not as a replacement for related tables.
""",
    "links": [("https://www.postgresql.org/docs/16/datatype.html", "Data Types overview (PostgreSQL 16 documentation)")],
}

L_PRACTICE = {
    "title": "Practice: Choosing and Using Data Types",
    "minutes": 50,
    "body": r"""## Learning objectives

- Practise choosing types and working with numbers, text, dates, arrays and JSON.

## Beginner

**Exercise 1.** Choose a type for each column of a `employees` table: `employee_id`, `name`, `email`,
`hire_date`, `salary`, `is_manager`, `last_login`, `phone`.

**Exercise 2.** Write one query that returns: the number of days from 2026-01-01 to 2026-07-01, the date 90
days after 2026-11-15, and the day name of 2026-07-04 (`to_char(..., 'Day')` pads the name; use `'FMDay'` to
remove padding).

## Intermediate

**Exercise 3.** Create `invoices(invoice_no text, issued date, due_days integer, amount numeric(10,2))` with
three rows, and list each invoice with its due date (`issued + due_days`) and the amount including 18% tax,
rounded to two decimals (`round(x, 2)`).

## Advanced

**Exercise 4.** Create `devices(device_id integer, specs jsonb)` with three devices whose specs contain
`ram_gb` and optional `"ports": [...]`. List the device id, RAM as an integer, and the number of ports
(`jsonb_array_length`, use `COALESCE(..., 0)` when there are no ports).

## Debugging exercise

A developer reports that monthly totals are off by a few cents:

```sql
CREATE TABLE payments (amount real);
```

Explain the cause and the fix (including how to convert the existing column).

## Real-world scenario

A ride-hailing app stores `pickup_time timestamp` without time zone, using the server's clock. The company
now operates in three countries. Explain what goes wrong and how to migrate.

## Solutions

- **Exercise 1**: `employee_id integer GENERATED ALWAYS AS IDENTITY`, `name text`, `email text`,
  `hire_date date`, `salary numeric(12,2)`, `is_manager boolean`, `last_login timestamptz`, `phone text`.
- **Debugging**: `real` is binary floating point; values such as 0.10 are approximations and sums drift.
  Fix: `ALTER TABLE payments ALTER COLUMN amount TYPE numeric(12,2) USING round(amount::numeric, 2);`
- **Scenario**: a `timestamp` value carries no zone, so 09:00 in two countries looks identical and comparing
  or sorting across countries is wrong. Migrate to `timestamptz`, telling PostgreSQL which zone the old
  values were in: `ALTER TABLE rides ALTER COLUMN pickup_time TYPE timestamptz USING pickup_time AT TIME
  ZONE 'UTC';` (use the zone the server clock was actually set to).
- Exercises 2 to 4: runnable solutions below.
""",
    "code": [
        {
            "name": "Solution: date calculations",
            "source": r"""SELECT DATE '2026-07-01' - DATE '2026-01-01'        AS days_between,
       DATE '2026-11-15' + 90                         AS plus_90,
       to_char(DATE '2026-07-04', 'FMDay')            AS day_name;
""",
            "output": """\
 days_between |  plus_90   | day_name 
--------------+------------+----------
          181 | 2027-02-13 | Saturday
(1 row)
""",
            "explain": "The `FM` prefix (fill mode) removes the padding that `Day` adds to make all names the same width.",
        },
        {
            "name": "Solution: invoices with due date and tax",
            "source": r"""CREATE TABLE invoices (invoice_no text, issued date, due_days integer, amount numeric(10,2));
INSERT INTO invoices VALUES
    ('INV-001', '2026-02-10', 30, 1000.00),
    ('INV-002', '2026-02-20', 15,  249.99),
    ('INV-003', '2026-03-01', 45,   80.50);

SELECT invoice_no,
       issued + due_days          AS due_date,
       amount,
       round(amount * 1.18, 2)    AS amount_with_tax
FROM invoices
ORDER BY invoice_no;
""",
            "output": """\
 invoice_no |  due_date  | amount  | amount_with_tax 
------------+------------+---------+-----------------
 INV-001    | 2026-03-12 | 1000.00 |         1180.00
 INV-002    | 2026-03-07 |  249.99 |          294.99
 INV-003    | 2026-04-15 |   80.50 |           94.99
(3 rows)
""",
            "explain": "`issued + due_days` adds an integer number of days to a date. `round(x, 2)` rounds to two decimals.",
        },
        {
            "name": "Solution: device specifications in jsonb",
            "source": r"""CREATE TABLE devices (device_id integer PRIMARY KEY, specs jsonb NOT NULL);
INSERT INTO devices VALUES
    (1, '{"ram_gb": 16, "ports": ["usb-c", "usb-c", "hdmi"]}'),
    (2, '{"ram_gb": 8}'),
    (3, '{"ram_gb": 32, "ports": ["thunderbolt"]}');

SELECT device_id,
       (specs ->> 'ram_gb')::integer                        AS ram_gb,
       COALESCE(jsonb_array_length(specs -> 'ports'), 0)    AS ports
FROM devices
ORDER BY device_id;
""",
            "output": """\
 device_id | ram_gb | ports 
-----------+--------+-------
         1 |     16 |     3
         2 |      8 |     0
         3 |     32 |     1
(3 rows)
""",
            "explain": "`specs -> 'ports'` is NULL when the key is missing; `jsonb_array_length(NULL)` is NULL, and `COALESCE` replaces it with 0.",
        },
    ],
}

L_QUIZ = {
    "title": "Quiz: Data Types",
    "minutes": 20,
    "body": "## Learning objectives\n\n- Check your understanding of PostgreSQL data types.\n",
    "quiz": [
        {"type": "mcq", "q": "Which type should store product prices?",
         "options": ["real", "double precision", "numeric(10,2)", "text"], "answer": 2,
         "explain": "numeric is exact; floating-point types introduce rounding errors."},
        {"type": "output", "q": "What does this print?", "code": "SELECT DATE '2026-03-10' - DATE '2026-03-01' AS d;",
         "answer": "9", "explain": "Subtracting two dates gives the number of days as an integer."},
        {"type": "truefalse", "q": "Changing the session TimeZone changes the values stored in a timestamptz column.", "answer": False,
         "explain": "timestamptz stores an absolute moment (UTC internally); the time zone only affects display."},
        {"type": "multi", "q": "Which values should normally be stored as text? (choose all)",
         "options": ["Phone number", "Quantity ordered", "Postcode", "ISBN", "Salary"], "answer": [0, 2, 3],
         "explain": "Identifiers that may contain leading zeros, spaces or letters are text; quantities and money are numbers."},
        {"type": "fill", "q": "The PostgreSQL shorthand for CAST('5' AS integer) is `'5'____`.", "answer": "::integer",
         "explain": "The double-colon operator casts a value to a type."},
        {"type": "output", "q": "What is the value of r?", "code": "SELECT '2.5'::numeric::integer AS r;", "answer": "3",
         "explain": "Casting numeric to integer rounds half away from zero."},
        {"type": "mcq", "q": "What does `meta ->> 'name'` return?",
         "options": ["jsonb", "text", "boolean", "an array"], "answer": 1,
         "explain": "->> extracts a value as text; -> extracts it as jsonb."},
        {"type": "debug", "q": "This query should find logins on 15 March 2026 but returns almost nothing. Why?",
         "code": "SELECT * FROM logins WHERE at = '2026-03-15';",
         "answer": "at is a timestamp; the literal becomes midnight, so only logins exactly at 00:00 match. Use at >= '2026-03-15' AND at < '2026-03-16'.",
         "explain": "Comparing a timestamp with a date literal compares with the start of that day."},
        {"type": "short", "q": "When is a separate table better than an array column?",
         "answer": "When the elements must be constrained by foreign keys, queried, joined, counted or updated individually.",
         "explain": "Arrays cannot have foreign keys on their elements and are awkward to join; a related table is normalised."},
    ],
}

L_ASSIGN = {
    "title": "Assignment: A Typed Event Booking Table",
    "minutes": 60,
    "body": """\
## Learning objectives

- Choose appropriate PostgreSQL data types (`integer`, `numeric`, `text`, `date`, `timestamptz`, `enum`, `jsonb`) for a real booking table.
- Use date arithmetic, UTC time-zone conversion, and JSON operators (`->>`) accurately in reporting queries.

## Design notes

Setting `SET TIME ZONE 'UTC';` at the top of your script ensures timestamp display and `(booked_at AT TIME ZONE 'UTC')::date` conversions stay identical regardless of the database server's local time zone. Notice how `enum` sorting follows the exact declaration order in `CREATE TYPE ticket_type AS ENUM (...)` rather than alphabetical order.
""",
    "assignment": {
        "title": "Event bookings with correct types",
        "brief": "A conference organiser needs a table of bookings. Choose good types, load sample data and produce a short report.",
        "requirements": [
            "Create an enum `ticket_type` with the values 'standard', 'student', 'vip' (in that order).",
            "Create `bookings` with: identity key, attendee email, ticket type, price (exact decimal), booked_at (timestamptz), event_date (date), and an optional jsonb `extras` (for example meal choice).",
            "Insert at least five bookings with fixed timestamps in different offsets.",
            "Report 1: each booking with email, ticket type, price, days between booking date (in UTC) and event date, and meal choice from extras (or 'none').",
            "Report 2: bookings sorted by ticket type (enum order) then email.",
            "Set the session time zone to UTC at the top of the script so the output is reproducible.",
        ],
        "rubric": [
            ("Appropriate types for every column, including enum and jsonb", 30),
            ("Sample data covers different time zones and optional extras", 15),
            ("Report 1 calculations correct (days, meal fallback)", 30),
            ("Report 2 ordering uses the enum order", 15),
            ("Readable, commented script", 10),
        ],
        "hints": [
            "`(booked_at AT TIME ZONE 'UTC')::date` gives the booking day in UTC.",
            "`COALESCE(extras ->> 'meal', 'none')` supplies a default.",
        ],
        "solution": {
            "name": "Reference solution: typed event bookings",
            "source": r"""SET TIME ZONE 'UTC';

CREATE TYPE ticket_type AS ENUM ('standard', 'student', 'vip');

CREATE TABLE bookings (
    booking_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    email      text          NOT NULL,
    ticket     ticket_type   NOT NULL,
    price      numeric(8,2)  NOT NULL,
    booked_at  timestamptz   NOT NULL,
    event_date date          NOT NULL,
    extras     jsonb
);

INSERT INTO bookings (email, ticket, price, booked_at, event_date, extras) VALUES
    ('zara@example.com',  'vip',      450.00, '2026-05-01 10:00+01',    '2026-06-20', '{"meal": "vegan"}'),
    ('amit@example.com',  'student',   60.00, '2026-05-30 23:30+05:30', '2026-06-20', NULL),
    ('lena@example.com',  'standard', 180.00, '2026-06-01 08:15-04',    '2026-06-20', '{"meal": "standard", "tshirt": "M"}'),
    ('chen@example.com',  'standard', 180.00, '2026-06-10 12:00+08',    '2026-06-20', '{"tshirt": "L"}'),
    ('ola@example.com',   'vip',      450.00, '2026-06-18 16:45+00',    '2026-06-20', '{"meal": "halal"}');

-- Report 1
SELECT email,
       ticket,
       price,
       event_date - (booked_at AT TIME ZONE 'UTC')::date AS days_before_event,
       COALESCE(extras ->> 'meal', 'none')               AS meal
FROM bookings
ORDER BY booking_id;

-- Report 2
SELECT ticket, email, price
FROM bookings
ORDER BY ticket, email;
""",
            "output": """\
      email       |  ticket  | price  | days_before_event |   meal   
------------------+----------+--------+-------------------+----------
 zara@example.com | vip      | 450.00 |                50 | vegan
 amit@example.com | student  |  60.00 |                21 | none
 lena@example.com | standard | 180.00 |                19 | standard
 chen@example.com | standard | 180.00 |                10 | none
 ola@example.com  | vip      | 450.00 |                 2 | halal
(5 rows)

  ticket  |      email       | price  
----------+------------------+--------
 standard | chen@example.com | 180.00
 standard | lena@example.com | 180.00
 student  | amit@example.com |  60.00
 vip      | ola@example.com  | 450.00
 vip      | zara@example.com | 450.00
(5 rows)
""",
            "explain": "Amit booked at 23:30 India time on 30 May, which is 18:00 UTC on the same day, so the UTC booking date is 30 May (21 days before the event).",
        },
    },
}

MODULE = {
    "title": "Data Types",
    "description": "Numbers, text, booleans, dates and times, enumerations, arrays and JSON, and how to choose the right type.",
    "sections": [
        {"title": "Concepts", "description": "PostgreSQL data types in depth.", "lessons": [L_NUM_TEXT, L_DATES, L_OTHER]},
        {"title": "Practice", "description": "Exercises on choosing and using types.", "lessons": [L_PRACTICE]},
        {"title": "Assessment", "description": "Quiz and assignment for module 3.", "lessons": [L_QUIZ, L_ASSIGN]},
    ],
}
