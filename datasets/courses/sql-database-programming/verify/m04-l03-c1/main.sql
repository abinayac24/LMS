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
