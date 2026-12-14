CREATE TABLE items (
    item_id    integer PRIMARY KEY,
    name       text    NOT NULL,
    price      integer NOT NULL,
    updated_at integer NOT NULL DEFAULT 1
);

CREATE TABLE price_audit (
    audit_id  integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    item_id   integer NOT NULL,
    op        text    NOT NULL,
    old_price integer,
    new_price integer
);

CREATE FUNCTION trg_normalize_item() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    NEW.name := btrim(NEW.name);
    IF TG_OP = 'UPDATE' THEN
        NEW.updated_at := OLD.updated_at + 1;
    END IF;
    RETURN NEW;
END;
$$;

CREATE FUNCTION trg_log_price() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        INSERT INTO price_audit (item_id, op, old_price, new_price) VALUES (NEW.item_id, TG_OP, NULL, NEW.price);
    ELSIF TG_OP = 'UPDATE' AND NEW.price IS DISTINCT FROM OLD.price THEN
        INSERT INTO price_audit (item_id, op, old_price, new_price) VALUES (NEW.item_id, TG_OP, OLD.price, NEW.price);
    ELSIF TG_OP = 'DELETE' THEN
        INSERT INTO price_audit (item_id, op, old_price, new_price) VALUES (OLD.item_id, TG_OP, OLD.price, NULL);
    END IF;
    RETURN NULL;
END;
$$;

CREATE TRIGGER biu_items BEFORE INSERT OR UPDATE ON items
FOR EACH ROW EXECUTE FUNCTION trg_normalize_item();

CREATE TRIGGER aiud_items AFTER INSERT OR UPDATE OR DELETE ON items
FOR EACH ROW EXECUTE FUNCTION trg_log_price();

INSERT INTO items (item_id, name, price) VALUES (1, '  Keyboard  ', 8500);
UPDATE items SET name = 'Mechanical Keyboard' WHERE item_id = 1;  -- price unchanged: no audit row!
UPDATE items SET price = 7900 WHERE item_id = 1;                 -- price changed: logged!

SELECT item_id, name, price, updated_at FROM items;
SELECT audit_id, item_id, op, old_price, new_price FROM price_audit ORDER BY audit_id;
