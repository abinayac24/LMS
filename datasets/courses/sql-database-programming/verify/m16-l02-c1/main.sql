CREATE TABLE customers (cid integer PRIMARY KEY, name text NOT NULL);
CREATE TABLE orders (oid integer PRIMARY KEY, cid integer REFERENCES customers (cid), cents integer NOT NULL);
CREATE TABLE tickets (tid integer PRIMARY KEY, cid integer REFERENCES customers (cid));

INSERT INTO customers VALUES (1, 'Asha'), (2, 'Bilal');
INSERT INTO orders VALUES (10, 1, 500), (11, 1, 700);
INSERT INTO tickets VALUES (100, 1), (101, 1), (102, 1);

WITH ord_agg AS (
    SELECT cid, COUNT(*) AS order_cnt, SUM(cents) AS spend_cents FROM orders GROUP BY cid
),
tkt_agg AS (
    SELECT cid, COUNT(*) AS ticket_cnt FROM tickets GROUP BY cid
)
SELECT c.cid, c.name,
       COALESCE(o.order_cnt, 0) AS orders,
       COALESCE(o.spend_cents, 0) AS spend_cents,
       COALESCE(t.ticket_cnt, 0) AS tickets
FROM customers c
LEFT JOIN ord_agg o ON o.cid = c.cid
LEFT JOIN tkt_agg t ON t.cid = c.cid
ORDER BY c.cid;
