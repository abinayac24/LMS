CREATE TABLE stock (
    sku          text    PRIMARY KEY,
    name         text    NOT NULL,
    qty          integer NOT NULL CHECK (qty >= 0),
    unit_cents   integer NOT NULL CHECK (unit_cents > 0),
    discontinued boolean NOT NULL DEFAULT false
);

CREATE TABLE archived_stock (
    sku        text PRIMARY KEY,
    name       text NOT NULL,
    unit_cents integer NOT NULL
);

CREATE TABLE discounts (
    sku        text PRIMARY KEY,
    minus_cents integer NOT NULL
);

INSERT INTO stock (sku, name, qty, unit_cents, discontinued) VALUES
    ('S-01', 'Desk Lamp', 5, 3200, false),
    ('S-02', 'VGA Adapter', 0, 1200, true),
    ('S-03', 'Laptop Stand', 4, 4500, false);

INSERT INTO stock (sku, name, qty, unit_cents)
VALUES
    ('S-01', 'Desk Lamp', 10, 3200),
    ('S-04', 'Webcam HD', 8, 6000)
ON CONFLICT (sku) DO UPDATE
SET qty = stock.qty + EXCLUDED.qty,
    unit_cents = EXCLUDED.unit_cents;

INSERT INTO discounts VALUES ('S-03', 500);

UPDATE stock s
SET unit_cents = s.unit_cents - d.minus_cents
FROM discounts d
WHERE s.sku = d.sku;

WITH archived AS (
    DELETE FROM stock
    WHERE qty = 0 AND discontinued = true
    RETURNING sku, name, unit_cents
)
INSERT INTO archived_stock (sku, name, unit_cents)
SELECT sku, name, unit_cents FROM archived;

SELECT sku, name, qty, unit_cents FROM stock ORDER BY sku;
SELECT sku, name, unit_cents FROM archived_stock ORDER BY sku;
