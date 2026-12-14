CREATE TABLE items (
    sku text PRIMARY KEY,
    qty integer NOT NULL CHECK (qty >= 0)
);
CREATE TABLE restock_log (
    log_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sku    text NOT NULL,
    added  integer NOT NULL
);
INSERT INTO items VALUES ('KB-1', 5);

CREATE FUNCTION norm_email(p_raw text) RETURNS text LANGUAGE sql IMMUTABLE AS $$
    SELECT lower(btrim(p_raw));
$$;

CREATE PROCEDURE restock_item(p_sku text, p_qty integer)
LANGUAGE plpgsql
AS $$
BEGIN
    IF p_qty <= 0 THEN RAISE EXCEPTION 'qty must be > 0'; END IF;
    UPDATE items SET qty = qty + p_qty WHERE sku = p_sku;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'unknown sku: %', p_sku;
    END IF;
    INSERT INTO restock_log (sku, added) VALUES (p_sku, p_qty);
END;
$$;

CALL restock_item('KB-1', 12);

SELECT norm_email('  Asha@Example.COM  ') AS normalized;
SELECT sku, qty FROM items;
SELECT log_id, sku, added FROM restock_log;
