SELECT CAST('42' AS integer) + 1   AS cast_standard,
       '3.7'::numeric::integer      AS rounded,
       '2026-05-01'::date           AS a_date,
       123::text || ' items'        AS number_as_text;

CREATE TYPE order_status AS ENUM ('new', 'paid', 'shipped', 'cancelled');
CREATE TABLE orders (order_id integer PRIMARY KEY, status order_status NOT NULL);
INSERT INTO orders VALUES (1, 'shipped'), (2, 'new'), (3, 'paid'), (4, 'cancelled');

-- Enums sort in declaration order, not alphabetically.
SELECT order_id, status FROM orders ORDER BY status;

SELECT order_id FROM orders WHERE status > 'paid' ORDER BY order_id;
