CREATE TABLE products (sku text, name text, price numeric(8,2));

INSERT INTO products VALUES
    ('KB-01', 'Keyboard', 49.90),
    ('MS-02', 'Mouse',    19.50),
    ('MN-03', 'Monitor', 189.00);

SELECT sku, name, price
FROM products
ORDER BY price DESC;
