CREATE TABLE inventory (
    item_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sku     text    NOT NULL UNIQUE,
    name    text    NOT NULL,
    qty     integer NOT NULL CHECK (qty >= 0)
);

INSERT INTO inventory (sku, name, qty)
VALUES ('A100', 'USB Cable', 10), ('B200', 'HDMI Adapter', 5)
RETURNING item_id, sku, qty;

-- Idempotent restock / upsert using EXCLUDED
INSERT INTO inventory (sku, name, qty)
VALUES ('A100', 'USB Cable', 15), ('C300', 'Webcam', 8)
ON CONFLICT (sku) DO UPDATE
SET qty = inventory.qty + EXCLUDED.qty
RETURNING item_id, sku, qty;
