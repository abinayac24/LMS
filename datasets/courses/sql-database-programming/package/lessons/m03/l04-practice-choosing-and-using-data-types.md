## Learning objectives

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

#### Example: Solution: date calculations

```sql
SELECT DATE '2026-07-01' - DATE '2026-01-01'        AS days_between,
       DATE '2026-11-15' + 90                         AS plus_90,
       to_char(DATE '2026-07-04', 'FMDay')            AS day_name;
```

Expected output:

```text
 days_between |  plus_90   | day_name 
--------------+------------+----------
          181 | 2027-02-13 | Saturday
(1 row)
```

The `FM` prefix (fill mode) removes the padding that `Day` adds to make all names the same width.

#### Example: Solution: invoices with due date and tax

```sql
CREATE TABLE invoices (invoice_no text, issued date, due_days integer, amount numeric(10,2));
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
```

Expected output:

```text
 invoice_no |  due_date  | amount  | amount_with_tax 
------------+------------+---------+-----------------
 INV-001    | 2026-03-12 | 1000.00 |         1180.00
 INV-002    | 2026-03-07 |  249.99 |          294.99
 INV-003    | 2026-04-15 |   80.50 |           94.99
(3 rows)
```

`issued + due_days` adds an integer number of days to a date. `round(x, 2)` rounds to two decimals.

#### Example: Solution: device specifications in jsonb

```sql
CREATE TABLE devices (device_id integer PRIMARY KEY, specs jsonb NOT NULL);
INSERT INTO devices VALUES
    (1, '{"ram_gb": 16, "ports": ["usb-c", "usb-c", "hdmi"]}'),
    (2, '{"ram_gb": 8}'),
    (3, '{"ram_gb": 32, "ports": ["thunderbolt"]}');

SELECT device_id,
       (specs ->> 'ram_gb')::integer                        AS ram_gb,
       COALESCE(jsonb_array_length(specs -> 'ports'), 0)    AS ports
FROM devices
ORDER BY device_id;
```

Expected output:

```text
 device_id | ram_gb | ports 
-----------+--------+-------
         1 |     16 |     3
         2 |      8 |     0
         3 |     32 |     1
(3 rows)
```

`specs -> 'ports'` is NULL when the key is missing; `jsonb_array_length(NULL)` is NULL, and `COALESCE` replaces it with 0.
