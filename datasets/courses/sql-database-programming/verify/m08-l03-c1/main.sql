CREATE TABLE customers (cid integer PRIMARY KEY, name text NOT NULL);
CREATE TABLE orders (oid integer PRIMARY KEY, cid integer REFERENCES customers (cid));
INSERT INTO customers VALUES (1, 'Asha'), (2, 'Bilal'), (3, 'Cara');
INSERT INTO orders VALUES (100, 1), (101, 1);

-- Ex1: customers with zero orders
SELECT c.cid, c.name
FROM customers c
LEFT JOIN orders o ON o.cid = c.cid
WHERE o.oid IS NULL
ORDER BY c.cid;

-- Ex5: bidirectional catalog diff using EXCEPT + UNION ALL
CREATE TABLE staging_skus (sku text PRIMARY KEY);
CREATE TABLE prod_skus (sku text PRIMARY KEY);
INSERT INTO staging_skus VALUES ('A1'), ('B2'), ('C3');
INSERT INTO prod_skus VALUES ('A1'), ('C3'), ('D4');

(SELECT 'missing_in_prod' AS status, sku FROM (SELECT sku FROM staging_skus EXCEPT SELECT sku FROM prod_skus) m)
UNION ALL
(SELECT 'extra_in_prod' AS status, sku FROM (SELECT sku FROM prod_skus EXCEPT SELECT sku FROM staging_skus) e)
ORDER BY status, sku;
