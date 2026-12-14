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
