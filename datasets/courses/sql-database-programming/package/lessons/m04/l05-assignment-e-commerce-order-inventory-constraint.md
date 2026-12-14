## Learning objectives

- design a 4-table relational schema enforcing business rules entirely through PostgreSQL constraints,
- combine `GENERATED ALWAYS AS IDENTITY`, `UNIQUE`, `CHECK`, `DEFAULT`, and `FOREIGN KEY` actions,
- verify constraint behaviour with sample inserts and cascading deletes.

## Design notes and edge cases

Model `customers`, `products`, `orders`, and `order_items`. Use `ON DELETE RESTRICT` between `customers` and `orders` (preserving order history), `ON DELETE CASCADE` between `orders` and `order_items`, a composite `PRIMARY KEY (order_id, product_id)` on `order_items`, and `CHECK` constraints ensuring positive quantities, non-negative prices, and valid order statuses (`'pending'`, `'paid'`, `'shipped'`, `'cancelled'`).

## Assignment: E-Commerce schema with constraints

Create `customers`, `products`, `orders`, and `order_items` in PostgreSQL 16 with full primary/foreign keys, `CHECK` rules, `DEFAULT` values, and `ON DELETE` policies, then query an order summary.

### Requirements

1. `customers` has identity PK, `name NOT NULL`, and `email NOT NULL UNIQUE`.
2. `products` has identity PK, `sku NOT NULL UNIQUE`, `price_cents > 0`, and `stock_qty >= 0`.
3. `orders` references `customers` with `ON DELETE RESTRICT`, defaults `status` to `'pending'`, and restricts `status` via `CHECK`.
4. `order_items` uses composite PK `(order_id, product_id)`, references `orders` (`ON DELETE CASCADE`) and `products` (`ON DELETE RESTRICT`), with `qty > 0` and `unit_price_cents > 0`.
5. Insert sample records, cancel/delete one test order (demonstrating `CASCADE` removes its items), and print remaining order totals.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Four normalized tables with keys | 25 |
| Named CHECK & UNIQUE constraints | 25 |
| Accurate ON DELETE CASCADE vs RESTRICT | 25 |
| Sample data & order total query | 15 |
| Deterministic ORDER BY & formatting | 10 |

### Hints

- Compute each order total by joining `orders`, `customers`, and `order_items` and summing `qty * unit_price_cents`.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: E-commerce constraints reference solution

```sql
CREATE TABLE customers (
    customer_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name        text NOT NULL,
    email       text NOT NULL UNIQUE
);

CREATE TABLE products (
    product_id  integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sku         text    NOT NULL UNIQUE,
    name        text    NOT NULL,
    price_cents integer NOT NULL CONSTRAINT chk_prod_price CHECK (price_cents > 0),
    stock_qty   integer NOT NULL CONSTRAINT chk_prod_stock CHECK (stock_qty >= 0)
);

CREATE TABLE orders (
    order_id    integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id integer NOT NULL REFERENCES customers (customer_id) ON DELETE RESTRICT,
    status      text    NOT NULL DEFAULT 'pending'
                        CONSTRAINT chk_order_status CHECK (status IN ('pending', 'paid', 'shipped', 'cancelled')),
    created_at  date    NOT NULL DEFAULT CURRENT_DATE
);

CREATE TABLE order_items (
    order_id         integer NOT NULL REFERENCES orders (order_id) ON DELETE CASCADE,
    product_id       integer NOT NULL REFERENCES products (product_id) ON DELETE RESTRICT,
    qty              integer NOT NULL CONSTRAINT chk_item_qty CHECK (qty > 0),
    unit_price_cents integer NOT NULL CONSTRAINT chk_item_price CHECK (unit_price_cents > 0),
    PRIMARY KEY (order_id, product_id)
);

INSERT INTO customers (name, email) VALUES ('Asha', 'asha@shop.test'), ('Bilal', 'bilal@shop.test');
INSERT INTO products (sku, name, price_cents, stock_qty) VALUES
    ('KB-1', 'Keyboard', 8500, 10),
    ('MS-2', 'Mouse', 2500, 25);

INSERT INTO orders (customer_id, status) VALUES (1, 'paid'), (2, 'pending');
INSERT INTO order_items (order_id, product_id, qty, unit_price_cents) VALUES
    (1, 1, 1, 8500),
    (1, 2, 2, 2500),
    (2, 2, 3, 2500);

-- Deleting order 2 cascades to its order_items automatically.
DELETE FROM orders WHERE order_id = 2;

SELECT o.order_id, c.name AS customer, o.status,
       SUM(oi.qty * oi.unit_price_cents) AS total_cents
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id
JOIN order_items oi ON oi.order_id = o.order_id
GROUP BY o.order_id, c.name, o.status
ORDER BY o.order_id;
```

Expected output:

```text
 order_id | customer | status | total_cents 
----------+----------+--------+-------------
        1 | Asha     | paid   |       13500
(1 row)
```

- Deleting order `2` deletes its `order_items` row automatically via `ON DELETE CASCADE`, leaving order `1` with total `13500` cents.
