CREATE TABLE daily_hits (
    day  date NOT NULL,
    path text NOT NULL,
    hits integer NOT NULL,
    PRIMARY KEY (day, path)
);

INSERT INTO daily_hits VALUES (DATE '2026-12-10', '/home', 120), (DATE '2026-12-10', '/docs', 45);
INSERT INTO daily_hits VALUES (DATE '2026-12-10', '/home', 30), (DATE '2026-12-10', '/pricing', 18)
ON CONFLICT (day, path) DO UPDATE SET hits = daily_hits.hits + EXCLUDED.hits;

SELECT day, path, hits FROM daily_hits ORDER BY path;

CREATE TABLE live_orders (order_id integer PRIMARY KEY, status text NOT NULL);
CREATE TABLE archived_orders (order_id integer PRIMARY KEY, status text NOT NULL);
INSERT INTO live_orders VALUES (1, 'paid'), (2, 'cancelled'), (3, 'cancelled');

WITH moved AS (
    DELETE FROM live_orders WHERE status = 'cancelled' RETURNING order_id, status
)
INSERT INTO archived_orders SELECT order_id, status FROM moved;

SELECT order_id, status FROM live_orders ORDER BY order_id;
SELECT order_id, status FROM archived_orders ORDER BY order_id;
