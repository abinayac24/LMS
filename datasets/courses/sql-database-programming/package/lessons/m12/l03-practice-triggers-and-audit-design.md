## Learning objectives

By the end of this practice lesson you will be able to:

- write `BEFORE` normalization/validation triggers and `AFTER` audit triggers,
- block updates/deletes on append-only audit tables,
- diagnose infinite recursion in `AFTER UPDATE` triggers.

## Exercise 1 (beginner): Append-only protection

Attach a `BEFORE UPDATE OR DELETE` trigger on `audit_events` that raises an exception preventing tampering.

## Exercise 2 (intermediate): Auto-maintaining parent stock on order items

Write an `AFTER INSERT OR DELETE` trigger on `order_lines` that decrements/restores `inventory.qty` (letting `CHECK (qty >= 0)` reject overselling!).

## Exercise 3 (intermediate): `BEFORE DELETE` soft-archive guard

Prevent deleting `'locked'` rows in `contracts` via a `BEFORE DELETE` trigger.

## Exercise 4 (debugging): Infinite recursion in AFTER UPDATE

```sql
CREATE FUNCTION bad_touch() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    UPDATE docs SET version = version + 1 WHERE id = NEW.id; -- BUG: fires AFTER UPDATE again forever!
    RETURN NULL;
END;
$$;
```

Modifying the same table inside an `AFTER UPDATE` trigger triggers the update trigger recursively until PostgreSQL hits maximum stack depth! Use a **`BEFORE UPDATE`** trigger and set `NEW.version := OLD.version + 1; RETURN NEW;`.

## Exercise 5 (advanced): Real-world scenario, column-level change history

Log only actual column changes (`title`, `status`) into `change_history` using `IS DISTINCT FROM` checks.

## Self-check challenge

Try running `UPDATE audit_events SET note = 'tampered' WHERE id = 1;` inside a `DO $$ ... EXCEPTION` block to confirm the `BEFORE UPDATE OR DELETE` trigger blocks tampering cleanly, and verify what happens when you attempt to order `50` units from `'USB-1'` (`stock` stays intact because `CHECK (qty >= 0)` aborts the trigger's `UPDATE` and rolls back the originating `INSERT` atomically without leaving partial records behind! Confirm also that updating a row's non-audited column (`name`) does not insert spurious entries into `price_audit` when `IS DISTINCT FROM` guards the trigger.

#### Example: Solutions 1 & 2: immutable audit protection and stock-sync trigger

```sql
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
```

Expected output:

```text
  sku  | qty 
-------+-----
 USB-1 |  10
(1 row)

 id |        note         
----+---------------------
  1 | sold 4 of USB-1
  2 | restored 4 of USB-1
(2 rows)
```

- Selling `4` drops `'USB-1'` to `6`, deleting the order line restores it to `10`, and `audit_events` cannot be edited or deleted.
