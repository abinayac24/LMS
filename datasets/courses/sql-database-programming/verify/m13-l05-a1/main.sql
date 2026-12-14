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
