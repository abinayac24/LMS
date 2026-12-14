CREATE TABLE products (id integer PRIMARY KEY, name text, price text);
INSERT INTO products VALUES (1, 'Pen', '1.5'), (2, 'Lamp', '19.99');

ALTER TABLE products ALTER COLUMN price TYPE numeric(8,2) USING price::numeric(8,2);
ALTER TABLE products ADD COLUMN in_stock boolean NOT NULL DEFAULT true;
ALTER TABLE products RENAME COLUMN name TO product_name;

SELECT id, product_name, price, in_stock FROM products ORDER BY id;
