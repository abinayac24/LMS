## Learning objectives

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

#### Example: Date arithmetic, extract and to_char

```sql
SELECT DATE '2026-03-15' + 30                         AS plus_30_days,
       DATE '2026-12-25' - DATE '2026-03-15'           AS days_until,
       DATE '2026-01-31' + INTERVAL '1 month'          AS month_later,
       extract(year FROM DATE '2026-03-15')            AS yr,
       extract(dow  FROM DATE '2026-03-15')            AS day_of_week,
       to_char(DATE '2026-03-15', 'Dy DD Mon YYYY')    AS formatted;

SELECT age(DATE '2026-03-15', DATE '2001-07-20')       AS age_interval,
       extract(year FROM age(DATE '2026-03-15', DATE '2001-07-20')) AS age_years,
       to_date('15/03/2026', 'DD/MM/YYYY')             AS parsed;
```

Expected output:

```text
 plus_30_days | days_until |     month_later     |  yr  | day_of_week |    formatted    
--------------+------------+---------------------+------+-------------+-----------------
 2026-04-14   |        285 | 2026-02-28 00:00:00 | 2026 |           0 | Sun 15 Mar 2026
(1 row)

      age_interval       | age_years |   parsed   
-------------------------+-----------+------------
 24 years 7 mons 26 days |        24 | 2026-03-15
(1 row)
```

- `date + 30` adds days; `date - date` returns a plain integer number of days.
- Adding an interval to a date produces a `timestamp`, so the time `00:00:00` appears. January 31 plus
  one month is clamped to February 28 (2026 is not a leap year).
- `dow` is 0 for Sunday; 15 March 2026 is a Sunday.
- `to_char` patterns: `Dy` short day name, `DD` day, `Mon` short month, `YYYY` year.
- `age` returns years, months and days; extracting `year` gives a person's age in whole years.
- `to_date` parses text in a stated format, which avoids ambiguity between day-first and month-first input.

#### Example: timestamptz across time zones and monthly truncation

```sql
SET TIME ZONE 'UTC';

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
```

Expected output:

```text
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
```

- The three inputs carry different offsets; PostgreSQL stores the absolute moment.
- In UTC, Asha's 09:00 India time is 03:30, so she logged in before Ben.
- Changing the session time zone changes only the **display**: the same moments are shown with `+05:30`.
- `date_trunc('month', at)` maps every moment to the first instant of its month, so `GROUP BY` counts logins
  per month (grouping is covered in module 7).

## Common mistakes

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
