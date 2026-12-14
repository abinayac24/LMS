CREATE TABLE inventory (sku text PRIMARY KEY, qty integer NOT NULL CHECK (qty >= 0));
CREATE TABLE order_lines (line_id integer PRIMARY KEY, sku text REFERENCES inventory (sku), qty integer NOT NULL CHECK (qty > 0));
CREATE TABLE audit_events (id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY, note text NOT NULL);

INSERT INTO inventory VALUES ('USB-1', 10);

CREATE FUNCTION trg_sync_stock() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        UPDATE inventory SET qty = qty - NEW.qty WHERE sku = NEW.sku;
        INSERT INTO audit_events (note) VALUES ('sold ' || NEW.qty || ' of ' || NEW.sku);
    ELSIF TG_OP = 'DELETE' THEN
        UPDATE inventory SET qty = qty + OLD.qty WHERE sku = OLD.sku;
        INSERT INTO audit_events (note) VALUES ('restored ' || OLD.qty || ' of ' || OLD.sku);
    END IF;
    RETURN NULL;
END;
$$;

CREATE FUNCTION trg_append_only() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'audit_events is append-only';
END;
$$;

CREATE TRIGGER ai_d_order_lines AFTER INSERT OR DELETE ON order_lines
FOR EACH ROW EXECUTE FUNCTION trg_sync_stock();

CREATE TRIGGER bu_d_audit BEFORE UPDATE OR DELETE ON audit_events
FOR EACH ROW EXECUTE FUNCTION trg_append_only();

INSERT INTO order_lines VALUES (1, 'USB-1', 4);
DELETE FROM order_lines WHERE line_id = 1;

SELECT sku, qty FROM inventory;
SELECT id, note FROM audit_events ORDER BY id;
