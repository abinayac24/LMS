## Learning objectives

- combine a `BEFORE` normalization/guardrail trigger and an `AFTER` audit trigger on `catalog_items`,
- enforce business state rules (`max 50% price drop in a single update`) inside a `BEFORE UPDATE` trigger,
- verify normal updates, blocked excessive price drops, and audit trail immutability in PostgreSQL 16.

## Design notes and edge cases

Create `catalog_items` and `catalog_audit`. Attach: (1) a `BEFORE INSERT OR UPDATE` trigger that trims `title`, bumps `version`, and rejects any single price drop exceeding 50% (`NEW.price_cents < OLD.price_cents * 0.5`); (2) an `AFTER INSERT OR UPDATE OR DELETE` trigger recording price/title changes into `catalog_audit`; and (3) a `BEFORE UPDATE OR DELETE` append-only guard on `catalog_audit`.

## Assignment: Catalog audit & price-guard triggers

Implement `BEFORE` price-drop validation, `AFTER` change auditing, and append-only audit protection on `catalog_items` and `catalog_audit`.

### Requirements

1. Create `catalog_items (item_id PK, title, price_cents > 0, version integer DEFAULT 1)` and `catalog_audit (audit_id PK, item_id, op, old_price, new_price)`.
2. `BEFORE INSERT OR UPDATE` trims `title`, increments `version` on `UPDATE`, and raises an exception if `NEW.price_cents * 2 < OLD.price_cents`.
3. `AFTER INSERT OR UPDATE OR DELETE` logs `price_cents` changes into `catalog_audit`.
4. `BEFORE UPDATE OR DELETE` on `catalog_audit` blocks edits/deletes with `RAISE EXCEPTION`.
5. Test inserting 2 items, applying a valid 20% discount, catching an invalid 70% drop and an audit-delete attempt via `DO $$ ... EXCEPTION`, and printing final tables.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Schema & clean trigger bindings | 20 |
| BEFORE trim, version bump & 50% drop guard | 30 |
| AFTER audit logging on price changes | 25 |
| Append-only audit protection & exception test | 15 |
| Deterministic queries & comments | 10 |

### Hints

- Multiply integer cents (`NEW.price_cents * 2 < OLD.price_cents`) to avoid integer truncation bugs on odd prices!

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Catalog triggers reference solution

```sql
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
```

Expected output:

```text
 item_id |  title   | price_cents | version 
---------+----------+-------------+---------
       1 | SSD 1TB  |        8000 |       2
       2 | RAM 32GB |        8000 |       1
(2 rows)

 audit_id | item_id |   op   | old_price | new_price 
----------+---------+--------+-----------+-----------
        1 |       1 | INSERT |           |     10000
        2 |       2 | INSERT |           |      8000
        3 |       1 | UPDATE |     10000 |      8000
(3 rows)

                 note                 
--------------------------------------
 catalog_audit is immutable
 price drop > 50% rejected for item 1
(2 rows)
```

- Item `1` drops validly from `10000` to `8000` (`version = 2`), while the `3000` drop and audit deletion are both blocked and logged cleanly.
