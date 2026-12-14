## Learning objectives

- combine `BEGIN`/`COMMIT`, `SAVEPOINT`, `SELECT ... FOR UPDATE`, and `SERIALIZABLE` / atomic conditional updates in PostgreSQL 16,
- prevent double-booking and overselling cleanly under constraints,
- record an atomic multi-step booking with partial rollback on optional add-ons.

## Design notes and edge cases

Build `events (event_id, title, seats_left >= 0)`, `bookings (booking_id, event_id, customer, qty, status)`, and `addons (booking_id, item, price_cents)`. Implement an atomic booking transaction that locks the event row with `FOR UPDATE`, verifies `seats_left >= qty`, decrements `seats_left`, creates the booking, attempts an optional add-on protected by a `SAVEPOINT`, rolls back only the failed add-on, and commits the confirmed seat booking cleanly.

## Assignment: Lock-safe ticket booking transaction

Write a PostgreSQL 16 transactional script using `FOR UPDATE`, `SAVEPOINT`, atomic seat checks, and deterministic verification queries.

### Requirements

1. Create `events`, `bookings`, and `addons` tables with `CHECK (seats_left >= 0)` and foreign keys.
2. Book 2 seats for `'Asha'` inside `BEGIN ... COMMIT` using `SELECT ... FOR UPDATE` / conditional update, inserting into `bookings`.
3. Use a `SAVEPOINT before_addon` inside the same transaction to try an invalid add-on or undo a cancelled add-on via `ROLLBACK TO SAVEPOINT before_addon`, then commit the valid booking.
4. Attempt an oversell (`qty = 100` when fewer seats remain) inside a separate transaction/block that leaves `seats_left` untouched.
5. Print final `events`, `bookings`, and `addons` tables sorted by primary key.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Schema & non-negative seat constraint | 20 |
| Row-locked atomic booking transaction | 30 |
| SAVEPOINT partial undo & commit | 25 |
| Oversell rejection leaving state consistent | 15 |
| Clean formatting & deterministic ORDER BY | 10 |

### Hints

- Remember to avoid `SELECT ... FOR UPDATE` outside a `BEGIN ... COMMIT` block (in autocommit mode locks release immediately after the single statement).

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Ticket booking transaction reference solution

```sql
CREATE TABLE events (
    event_id   integer PRIMARY KEY,
    title      text    NOT NULL,
    seats_left integer NOT NULL CHECK (seats_left >= 0)
);

CREATE TABLE bookings (
    booking_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    event_id   integer NOT NULL REFERENCES events (event_id),
    customer   text    NOT NULL,
    seats      integer NOT NULL CHECK (seats > 0),
    status     text    NOT NULL CHECK (status IN ('confirmed', 'cancelled'))
);

CREATE TABLE addons (
    addon_id    integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    booking_id  integer NOT NULL REFERENCES bookings (booking_id),
    item        text    NOT NULL,
    price_cents integer NOT NULL CHECK (price_cents > 0)
);

INSERT INTO events VALUES (1, 'PostgreSQL Conf', 5);

BEGIN;
DO $$
DECLARE
    v_seats integer;
    v_bid   integer;
BEGIN
    SELECT seats_left INTO v_seats FROM events WHERE event_id = 1 FOR UPDATE;
    IF v_seats < 2 THEN RAISE EXCEPTION 'sold out'; END IF;
    UPDATE events SET seats_left = seats_left - 2 WHERE event_id = 1;
    INSERT INTO bookings (event_id, customer, seats, status)
    VALUES (1, 'Asha', 2, 'confirmed') RETURNING booking_id INTO v_bid;
    INSERT INTO addons (booking_id, item, price_cents) VALUES (v_bid, 'Workshop Pass', 5000);
END;
$$;
SAVEPOINT before_extra_addon;
INSERT INTO addons (booking_id, item, price_cents) VALUES (1, 'VIP Parking', 2000);
ROLLBACK TO SAVEPOINT before_extra_addon;
COMMIT;

-- Attempt oversell of 10 seats cleanly rolled back
DO $$
BEGIN
    UPDATE events SET seats_left = seats_left - 10 WHERE event_id = 1;
EXCEPTION WHEN check_violation THEN
    INSERT INTO bookings (event_id, customer, seats, status) VALUES (1, 'Oversell-Cancelled', 10, 'cancelled');
END;
$$;

SELECT event_id, title, seats_left FROM events;
SELECT booking_id, event_id, customer, seats, status FROM bookings ORDER BY booking_id;
SELECT addon_id, booking_id, item, price_cents FROM addons ORDER BY addon_id;
```

Expected output:

```text
 event_id |      title      | seats_left 
----------+-----------------+------------
        1 | PostgreSQL Conf |          3
(1 row)

 booking_id | event_id |      customer      | seats |  status   
------------+----------+--------------------+-------+-----------
          1 |        1 | Asha               |     2 | confirmed
          2 |        1 | Oversell-Cancelled |    10 | cancelled
(2 rows)

 addon_id | booking_id |     item      | price_cents 
----------+------------+---------------+-------------
        1 |          1 | Workshop Pass |        5000
(1 row)
```

- `FOR UPDATE` locks event `1` while decrementing `5 -> 3` seats; `ROLLBACK TO SAVEPOINT before_extra_addon` removes `'VIP Parking'` while preserving `'Workshop Pass'` and Asha's booking.
- The `10`-seat oversell hits `CHECK (seats_left >= 0)` (`check_violation`), keeping `seats_left = 3`.
