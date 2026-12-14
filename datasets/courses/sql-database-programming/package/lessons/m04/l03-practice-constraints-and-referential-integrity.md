## Learning objectives

By the end of this practice lesson you will be able to:

- translate business rules into `CHECK`, `UNIQUE`, and composite `PRIMARY KEY` constraints,
- design multi-table schemas with safe `ON DELETE` policies,
- diagnose `NULL`-bypassed `CHECK` bugs and missing unique constraints.

## Exercise 1 (beginner): Student grading constraints

Create a `grades` table ensuring `score` is an integer between `0` and `100` inclusive and `letter` is in `('A','B','C','D','F')`.

## Exercise 2 (intermediate): Composite unique seat reservation

Create a `seat_bookings` table for `(flight_id, seat_code)` so the same seat on the same flight can never be booked twice, while the same `seat_code` (`'12A'`) can be booked on different flights.

## Exercise 3 (intermediate): Date-range validity check

Create a `hotel_stays` table enforcing `check_out > check_in` with a named table constraint `chk_stay_dates`.

## Exercise 4 (debugging): NULL slipping past CHECK

```sql
CREATE TABLE items (
    item_id integer PRIMARY KEY,
    qty     integer CHECK (qty >= 0) -- BUG: allows INSERT INTO items VALUES (1, NULL)!
);
```

Because `NULL >= 0` evaluates to `UNKNOWN` (not `FALSE`), PostgreSQL allows `NULL` into `qty`. Add `NOT NULL` (`qty integer NOT NULL CHECK (qty >= 0)`).

## Exercise 5 (advanced): Real-world scenario, multi-tenant user emails

In a multi-tenant SaaS app, the same email address may belong to two different companies (`tenant_id`), yet must be unique *within* a company. Use `UNIQUE (tenant_id, email)` plus a case-insensitive check or normalized lowercase constraint `CHECK (email = lower(email))`.

## Self-check challenge

Verify that inserting `'Admin@Acme.test'` (with uppercase letters) into `tenant_users` is rejected by the `CHECK` constraint, and confirm that inserting `'12A'` on flight `101` a second time raises a `unique_violation` error referencing `uq_flight_seat`.

#### Example: Solutions 1-3 & 5: constraints, composite UNIQUE and multi-tenant SaaS users

```sql
CREATE TABLE seat_bookings (
    booking_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    flight_id  integer NOT NULL,
    seat_code  text    NOT NULL,
    passenger  text    NOT NULL,
    CONSTRAINT uq_flight_seat UNIQUE (flight_id, seat_code)
);

CREATE TABLE hotel_stays (
    stay_id   integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    guest     text NOT NULL,
    check_in  date NOT NULL,
    check_out date NOT NULL,
    CONSTRAINT chk_stay_dates CHECK (check_out > check_in)
);

CREATE TABLE tenant_users (
    user_id   integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tenant_id integer NOT NULL,
    email     text    NOT NULL CHECK (email = lower(email) AND position('@' IN email) > 1),
    CONSTRAINT uq_tenant_email UNIQUE (tenant_id, email)
);

INSERT INTO seat_bookings (flight_id, seat_code, passenger)
VALUES (101, '12A', 'Asha'), (102, '12A', 'Bilal');

INSERT INTO hotel_stays (guest, check_in, check_out)
VALUES ('Cara', DATE '2026-06-10', DATE '2026-06-14');

INSERT INTO tenant_users (tenant_id, email)
VALUES (1, 'admin@acme.test'), (2, 'admin@acme.test');

SELECT flight_id, seat_code, passenger FROM seat_bookings ORDER BY flight_id;
SELECT tenant_id, email FROM tenant_users ORDER BY tenant_id;
```

Expected output:

```text
 flight_id | seat_code | passenger 
-----------+-----------+-----------
       101 | 12A       | Asha
       102 | 12A       | Bilal
(2 rows)

 tenant_id |      email      
-----------+-----------------
         1 | admin@acme.test
         2 | admin@acme.test
(2 rows)
```

- `uq_flight_seat` allows `'12A'` on flight `101` and flight `102`, while rejecting a second `'12A'` on flight `101`.
- `uq_tenant_email` scopes uniqueness per `tenant_id` and rejects uppercase/malformed emails.
