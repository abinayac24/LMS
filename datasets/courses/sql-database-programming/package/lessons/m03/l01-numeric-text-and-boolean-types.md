## Learning objectives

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

#### Example: Exact numeric versus floating point

```sql
SELECT 0.1::numeric + 0.2::numeric                   AS numeric_sum,
       (0.1::numeric + 0.2::numeric) = 0.3           AS numeric_equal,
       0.1::double precision + 0.2::double precision = 0.3::double precision AS float_equal;

CREATE TABLE prices (item text, amount numeric(8,2), weight_kg real);
INSERT INTO prices VALUES ('Tea', 3.456, 0.25), ('Rice', 12, 5);
SELECT item, amount, weight_kg, amount * 3 AS three_items
FROM prices
ORDER BY item;
```

Expected output:

```text
 numeric_sum | numeric_equal | float_equal 
-------------+---------------+-------------
         0.3 | t             | f
(1 row)

 item | amount | weight_kg | three_items 
------+--------+-----------+-------------
 Rice |  12.00 |         5 |       36.00
 Tea  |   3.46 |      0.25 |       10.38
(2 rows)
```

- With `numeric`, `0.1 + 0.2` is exactly `0.3`, so the comparison is true (`t`).
- With `double precision` the same sum is 0.30000000000000004, so the comparison is false (`f`).
- `3.456` was rounded to `3.46` when stored in `numeric(8,2)`; `12` is shown as `12.00`.
- `real` is fine for a weight measurement, where a tiny binary rounding error does not matter.

#### Example: Text comparison, lengths and booleans

```sql
SELECT '10' < '9'               AS text_compare,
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
```

Expected output:

```text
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
```

- Text compares character by character: `'1'` sorts before `'9'`, so `'10' < '9'` is true.
- `length` counts characters (5) while `octet_length` counts UTF-8 bytes (6, because `é` takes two).
- Casting to `char(4)` pads with spaces, but trailing spaces of `char` are removed when it is converted to
  text for `||`, so the result is `ab|`. This surprising behaviour is one reason to avoid `char(n)`.
- `true AND NULL` is NULL (shown as an empty cell); `true OR NULL` is true.
- `WHERE enabled` keeps only true rows. `IS NOT TRUE` returns false **and** NULL rows.

## Common mistakes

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
