## Learning objectives

By the end of this lesson you will be able to:

- create reusable PostgreSQL **trigger functions** (`RETURNS trigger`) and attach them with `CREATE TRIGGER`,
- choose cleanly between `BEFORE` vs `AFTER` triggers and `FOR EACH ROW` vs `FOR EACH STATEMENT`,
- inspect `TG_OP`, `NEW`, and `OLD` record variables inside row-level triggers.

## How triggers work in PostgreSQL

Unlike MySQL or SQL Server where the trigger body lives inline inside `CREATE TRIGGER`, PostgreSQL separates them into two steps:
1. Define a **trigger function** returning `trigger` (`CREATE FUNCTION fn() RETURNS trigger LANGUAGE plpgsql AS $$ ... $$;`).
2. Bind it to one or more tables with `CREATE TRIGGER trg_name BEFORE INSERT OR UPDATE ON tbl FOR EACH ROW EXECUTE FUNCTION fn();`.

## Choosing `BEFORE` vs `AFTER` and `NEW` vs `OLD`

| Timing | Can modify `NEW`? | `OLD` available on... | Typical use |
|---|---|---|---|
| `BEFORE ... FOR EACH ROW` | Yes (e.g., set `NEW.updated_at`) | `UPDATE`, `DELETE` | Normalize fields, auto-timestamps, validate cross-row rules |
| `AFTER ... FOR EACH ROW` | No (`NEW` already written) | `UPDATE`, `DELETE` | Write immutable audit log rows, update summary tables |

**Return value rule:** in a `BEFORE` row trigger, returning `NEW` applies the change (and `RETURN NULL;` skips that row silently); in an `AFTER` row trigger, the return value is ignored (`RETURN NULL;` is standard); for `DELETE`, return `OLD` in `BEFORE DELETE`!

## Common mistakes

- Using `BEFORE` to write to an `audit_log` when another `BEFORE` trigger or constraint might still abort/modify the row — always write audit trails in **`AFTER`** triggers!
- Writing an `AFTER UPDATE` trigger that runs `UPDATE same_table ...`, causing infinite trigger recursion! Use `BEFORE UPDATE` and mutate `NEW.col := ...;` directly instead.

#### Example: BEFORE auto-timestamp trigger and AFTER audit log trigger

```sql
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
```

Expected output:

```text
 item_id |        name         | price | updated_at 
---------+---------------------+-------+------------
       1 | Mechanical Keyboard |  7900 |          3
(1 row)

 audit_id | item_id |   op   | old_price | new_price 
----------+---------+--------+-----------+-----------
        1 |       1 | INSERT |           |      8500
        2 |       1 | UPDATE |      8500 |      7900
(2 rows)
```

- `BEFORE` trims `'  Keyboard  '` and increments `updated_at` on updates without firing extra `UPDATE` statements.
- `AFTER` checks `NEW.price IS DISTINCT FROM OLD.price` so renaming the item doesn't clutter `price_audit`.
