CREATE TABLE orders (
    order_id       integer PRIMARY KEY,
    region         text    NOT NULL,
    rep            text    NOT NULL,
    status         text    NOT NULL CHECK (status IN ('paid', 'pending', 'cancelled')),
    amount_cents   integer NOT NULL,
    discount_cents integer
);

INSERT INTO orders VALUES
    (1, 'North', 'Asha', 'paid', 12000, 1000),
    (2, 'North', 'Asha', 'paid', 8000, NULL),
    (3, 'North', 'Cara', 'cancelled', 5000, NULL),
    (4, 'South', 'Bilal', 'paid', 15000, 1500),
    (5, 'South', 'Asha', 'paid', 9000, 500),
    (6, 'West', 'Bilal', 'paid', 11000, NULL),
    (7, 'West', 'Cara', 'pending', 7000, 0);

-- Query 1: per-region summary
SELECT region,
       COUNT(*) AS total_orders,
       COUNT(*) FILTER (WHERE status = 'paid') AS paid_orders,
       COALESCE(SUM(amount_cents) FILTER (WHERE status = 'paid'), 0) AS paid_revenue,
       ROUND(AVG(COALESCE(discount_cents, 0)), 1) AS avg_disc_all
FROM orders
GROUP BY region
ORDER BY region;

-- Query 2: reps with >= 2 paid orders
SELECT rep,
       COUNT(*) AS paid_count,
       SUM(amount_cents) AS paid_revenue,
       STRING_AGG(DISTINCT region, ', ' ORDER BY region) AS regions
FROM orders
WHERE status = 'paid'
GROUP BY rep
HAVING COUNT(*) >= 2
ORDER BY paid_revenue DESC, rep;

-- Query 3: ROLLUP breakdown
SELECT CASE WHEN GROUPING(region) = 1 THEN 'ALL' ELSE region END AS region,
       CASE WHEN GROUPING(status) = 1 THEN 'SUBTOTAL' ELSE status END AS status,
       SUM(amount_cents) AS gross_cents
FROM orders
GROUP BY ROLLUP (region, status)
ORDER BY GROUPING(region), region, GROUPING(status), status;
