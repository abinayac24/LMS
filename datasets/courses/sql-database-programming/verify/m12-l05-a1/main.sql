CREATE TABLE catalog_items (
    item_id     integer PRIMARY KEY,
    title       text    NOT NULL,
    price_cents integer NOT NULL CHECK (price_cents > 0),
    version     integer NOT NULL DEFAULT 1
);

CREATE TABLE catalog_audit (
    audit_id  integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    item_id   integer NOT NULL,
    op        text    NOT NULL,
    old_price integer,
    new_price integer
);

CREATE TABLE blocked_ops (note text NOT NULL);

CREATE FUNCTION trg_guard_catalog() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    NEW.title := btrim(NEW.title);
    IF TG_OP = 'UPDATE' THEN
        IF NEW.price_cents * 2 < OLD.price_cents THEN
            RAISE EXCEPTION 'price drop > 50%% rejected for item %', OLD.item_id;
        END IF;
        NEW.version := OLD.version + 1;
    END IF;
    RETURN NEW;
END;
$$;

CREATE FUNCTION trg_audit_catalog() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        INSERT INTO catalog_audit (item_id, op, old_price, new_price) VALUES (NEW.item_id, TG_OP, NULL, NEW.price_cents);
    ELSIF TG_OP = 'UPDATE' AND NEW.price_cents IS DISTINCT FROM OLD.price_cents THEN
        INSERT INTO catalog_audit (item_id, op, old_price, new_price) VALUES (NEW.item_id, TG_OP, OLD.price_cents, NEW.price_cents);
    ELSIF TG_OP = 'DELETE' THEN
        INSERT INTO catalog_audit (item_id, op, old_price, new_price) VALUES (OLD.item_id, TG_OP, OLD.price_cents, NULL);
    END IF;
    RETURN NULL;
END;
$$;

CREATE FUNCTION trg_readonly_audit() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'catalog_audit is immutable';
END;
$$;

CREATE TRIGGER biu_catalog BEFORE INSERT OR UPDATE ON catalog_items FOR EACH ROW EXECUTE FUNCTION trg_guard_catalog();
CREATE TRIGGER aiud_catalog AFTER INSERT OR UPDATE OR DELETE ON catalog_items FOR EACH ROW EXECUTE FUNCTION trg_audit_catalog();
CREATE TRIGGER bud_audit BEFORE UPDATE OR DELETE ON catalog_audit FOR EACH ROW EXECUTE FUNCTION trg_readonly_audit();

INSERT INTO catalog_items (item_id, title, price_cents) VALUES (1, '  SSD 1TB  ', 10000), (2, 'RAM 32GB', 8000);
UPDATE catalog_items SET price_cents = 8000 WHERE item_id = 1; -- valid 20% drop

DO $$
BEGIN
    UPDATE catalog_items SET price_cents = 3000 WHERE item_id = 1; -- 70% drop blocked
EXCEPTION WHEN OTHERS THEN
    INSERT INTO blocked_ops VALUES (SQLERRM);
END;
$$;

DO $$
BEGIN
    DELETE FROM catalog_audit WHERE audit_id = 1; -- immutable guard
EXCEPTION WHEN OTHERS THEN
    INSERT INTO blocked_ops VALUES (SQLERRM);
END;
$$;

SELECT item_id, title, price_cents, version FROM catalog_items ORDER BY item_id;
SELECT audit_id, item_id, op, old_price, new_price FROM catalog_audit ORDER BY audit_id;
SELECT note FROM blocked_ops ORDER BY note;
