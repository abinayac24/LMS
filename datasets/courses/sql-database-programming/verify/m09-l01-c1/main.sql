CREATE TABLE customers (cid integer PRIMARY KEY, name text NOT NULL);
CREATE TABLE orders (oid integer PRIMARY KEY, cid integer REFERENCES customers (cid), amount integer NOT NULL);

INSERT INTO customers VALUES (1, 'Asha'), (2, 'Bilal'), (3, 'Cara');
INSERT INTO orders VALUES (10, 1, 50), (11, 1, 200), (12, 1, 120), (13, 2, 90);

-- Above-average orders
SELECT oid, cid, amount
FROM orders
WHERE amount > (SELECT AVG(amount) FROM orders)
ORDER BY oid;

-- Customers with zero orders via NOT EXISTS
SELECT c.cid, c.name
FROM customers c
WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.cid = c.cid)
ORDER BY c.cid;

-- Top 2 highest orders per customer via LEFT JOIN LATERAL
SELECT c.name, t.oid, t.amount
FROM customers c
LEFT JOIN LATERAL (
    SELECT o.oid, o.amount
    FROM orders o
    WHERE o.cid = c.cid
    ORDER BY o.amount DESC, o.oid
    LIMIT 2
) t ON true
ORDER BY c.cid, t.amount DESC NULLS LAST;
