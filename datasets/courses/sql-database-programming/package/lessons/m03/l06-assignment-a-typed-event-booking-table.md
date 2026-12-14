## Learning objectives

- Choose appropriate PostgreSQL data types (`integer`, `numeric`, `text`, `date`, `timestamptz`, `enum`, `jsonb`) for a real booking table.
- Use date arithmetic, UTC time-zone conversion, and JSON operators (`->>`) accurately in reporting queries.

## Design notes

Setting `SET TIME ZONE 'UTC';` at the top of your script ensures timestamp display and `(booked_at AT TIME ZONE 'UTC')::date` conversions stay identical regardless of the database server's local time zone. Notice how `enum` sorting follows the exact declaration order in `CREATE TYPE ticket_type AS ENUM (...)` rather than alphabetical order.

## Assignment: Event bookings with correct types

A conference organiser needs a table of bookings. Choose good types, load sample data and produce a short report.

### Requirements

1. Create an enum `ticket_type` with the values 'standard', 'student', 'vip' (in that order).
2. Create `bookings` with: identity key, attendee email, ticket type, price (exact decimal), booked_at (timestamptz), event_date (date), and an optional jsonb `extras` (for example meal choice).
3. Insert at least five bookings with fixed timestamps in different offsets.
4. Report 1: each booking with email, ticket type, price, days between booking date (in UTC) and event date, and meal choice from extras (or 'none').
5. Report 2: bookings sorted by ticket type (enum order) then email.
6. Set the session time zone to UTC at the top of the script so the output is reproducible.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Appropriate types for every column, including enum and jsonb | 30 |
| Sample data covers different time zones and optional extras | 15 |
| Report 1 calculations correct (days, meal fallback) | 30 |
| Report 2 ordering uses the enum order | 15 |
| Readable, commented script | 10 |

### Hints

- `(booked_at AT TIME ZONE 'UTC')::date` gives the booking day in UTC.
- `COALESCE(extras ->> 'meal', 'none')` supplies a default.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Reference solution: typed event bookings

```sql
SET TIME ZONE 'UTC';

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
```

Expected output:

```text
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
```

Amit booked at 23:30 India time on 30 May, which is 18:00 UTC on the same day, so the UTC booking date is 30 May (21 days before the event).
