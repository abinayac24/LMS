-- Normalized 3NF design for orders: customers, products, orders, order_items
CREATE TABLE customers (
    customer_id integer PRIMARY KEY,
    name        text NOT NULL,
    email       text NOT NULL UNIQUE
);

CREATE TABLE products (
    product_id  integer PRIMARY KEY,
    name        text    NOT NULL,
    list_cents  integer NOT NULL CHECK (list_cents > 0)
);

CREATE TABLE orders (
    order_id    integer PRIMARY KEY,
    customer_id integer NOT NULL REFERENCES customers (customer_id),
    ordered_on  date    NOT NULL
);

CREATE TABLE order_items (
    order_id         integer NOT NULL REFERENCES orders (order_id),
    product_id       integer NOT NULL REFERENCES products (product_id),
    qty              integer NOT NULL CHECK (qty > 0),
    paid_unit_cents  integer NOT NULL CHECK (paid_unit_cents > 0),
    PRIMARY KEY (order_id, product_id)
);

INSERT INTO customers VALUES (1, 'Asha', 'asha@shop.test');
INSERT INTO products VALUES (10, 'Keyboard', 8000);
INSERT INTO orders VALUES (100, 1, DATE '2026-12-01');
INSERT INTO order_items VALUES (100, 10, 2, 8000);

-- Updating product catalog price tomorrow leaves historical order_items.paid_unit_cents accurate!
UPDATE products SET list_cents = 9500 WHERE product_id = 10;

SELECT o.order_id, c.name, p.name AS product, oi.qty, oi.paid_unit_cents, p.list_cents AS current_list
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id
JOIN order_items oi ON oi.order_id = o.order_id
JOIN products p ON p.product_id = oi.product_id;
