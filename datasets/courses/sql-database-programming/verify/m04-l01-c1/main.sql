CREATE TABLE products (
    product_id  integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sku         text    NOT NULL UNIQUE,
    name        text    NOT NULL,
    price_cents integer NOT NULL CONSTRAINT chk_price_pos CHECK (price_cents > 0),
    discount_pc integer NOT NULL DEFAULT 0 CONSTRAINT chk_disc_range CHECK (discount_pc BETWEEN 0 AND 90),
    active      boolean NOT NULL DEFAULT true
);

INSERT INTO products (sku, name, price_cents, discount_pc)
VALUES
    ('SKU-01', 'Mechanical Keyboard', 8500, 10),
    ('SKU-02', 'USB-C Hub', 4200, DEFAULT);

SELECT sku, name, price_cents, discount_pc, active
FROM products
ORDER BY sku;
