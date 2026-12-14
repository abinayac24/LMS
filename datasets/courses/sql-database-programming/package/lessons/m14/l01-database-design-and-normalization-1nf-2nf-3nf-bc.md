## Learning objectives

By the end of this lesson you will be able to:

- identify **insertion, update, and deletion anomalies** in unnormalized tables,
- normalize schemas step-by-step through **1NF**, **2NF**, **3NF**, and **BCNF**,
- model 1-to-1, 1-to-many, and many-to-many relationships cleanly with junction tables.

## Why normalization prevents bugs

Imagine storing `(order_id, customer_name, customer_email, product_name, price)` in one flat table:
- **Update anomaly:** changing a customer's email forces updating 200 historical order rows; missing one creates contradictions!
- **Insertion anomaly:** you cannot store a new customer until they place an order.
- **Deletion anomaly:** deleting a customer's only order erases the customer's email too!

## The normal forms in plain language

1. **1NF (First Normal Form):** every column holds one atomic value (no comma-separated `'tags: a,b,c'` strings where relational querying is needed) and rows have a primary key.
2. **2NF (Second Normal Form):** applies to composite primary keys — every non-key column must depend on the **whole** composite key, not just part of it (e.g., `product_name` depends only on `product_id`, not `(order_id, product_id)`).
3. **3NF (Third Normal Form):** no transitive dependencies — non-key columns depend *only* on the primary key (`"every non-key attribute depends on the key, the whole key, and nothing but the key"`). Example: storing `dept_name` inside `employees` depends on `dept_id`, not `emp_id`; move `dept_name` to `departments`.
4. **BCNF (Boyce-Codd Normal Form):** every determinant (any column set that uniquely determines another) must be a candidate key.

## Common mistakes

- Packing comma-separated IDs (`'12,15,28'`) into one `text` column instead of a proper many-to-many junction table — breaking foreign keys, indexes, and joins!
- Forgetting to snapshot point-in-time historical values (e.g., copying `unit_price_cents` onto `order_items` at purchase time is NOT a normalization mistake — past order prices are an attribute of the order line, independent of future catalog price changes!).

#### Example: Refactoring an unnormalized flat table into 3NF tables

```sql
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
```

Expected output:

```text
 order_id | name | product  | qty | paid_unit_cents | current_list 
----------+------+----------+-----+-----------------+--------------
      100 | Asha | Keyboard |   2 |            8000 |         9500
(1 row)
```

- Updating `products.list_cents` to `9500` updates in one place (no update anomaly), while `order_items.paid_unit_cents` preserves the exact `8000` price paid on `2026-12-01`.
