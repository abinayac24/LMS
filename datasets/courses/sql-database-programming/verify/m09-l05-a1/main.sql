CREATE TABLE customers (cid integer PRIMARY KEY, name text NOT NULL);
CREATE TABLE orders (
    oid          integer PRIMARY KEY,
    cid          integer NOT NULL REFERENCES customers (cid),
    category     text    NOT NULL,
    amount_cents integer NOT NULL
);

INSERT INTO customers VALUES (1, 'Asha'), (2, 'Bilal'), (3, 'Cara'), (4, 'Dev');
INSERT INTO orders VALUES
    (1, 1, 'Books', 3500),
    (2, 1, 'Tech', 12000),
    (3, 2, 'Books', 2200),
    (4, 3, 'Tech', 8000),
    (5, 3, 'Tech', 9500);

-- Customers with zero orders
SELECT cid, name FROM customers c
WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.cid = c.cid)
ORDER BY cid;

-- Highest single order per customer via LATERAL
SELECT c.name, top.oid, top.amount_cents
FROM customers c
LEFT JOIN LATERAL (
    SELECT o.oid, o.amount_cents FROM orders o WHERE o.cid = c.cid ORDER BY o.amount_cents DESC, o.oid LIMIT 1
) top ON true
ORDER BY c.cid;

CREATE VIEW v_customer_summary AS
SELECT c.cid, c.name, COUNT(o.oid) AS order_count, COALESCE(SUM(o.amount_cents), 0) AS spend_cents
FROM customers c
LEFT JOIN orders o ON o.cid = c.cid
GROUP BY c.cid, c.name;

CREATE MATERIALIZED VIEW mv_category_totals AS
SELECT category, SUM(amount_cents) AS total_cents
FROM orders
GROUP BY category;

INSERT INTO orders VALUES (6, 4, 'Books', 4000);

SELECT cid, name, order_count, spend_cents FROM v_customer_summary ORDER BY cid;
SELECT category, total_cents FROM mv_category_totals ORDER BY category;
REFRESH MATERIALIZED VIEW mv_category_totals;
SELECT category, total_cents FROM mv_category_totals ORDER BY category;
