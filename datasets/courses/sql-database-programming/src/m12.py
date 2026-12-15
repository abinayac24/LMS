from h import C, L, M, Q, S, links

L1 = L("Triggers in PostgreSQL: BEFORE/AFTER, NEW/OLD and Audit Logs", 50, r"""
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
""", code=[
    C("BEFORE auto-timestamp trigger and AFTER audit log trigger", r"""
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
""", output=r"""
 item_id |        name         | price | updated_at 
---------+---------------------+-------+------------
       1 | Mechanical Keyboard |  7900 |          3
(1 row)

 audit_id | item_id |   op   | old_price | new_price 
----------+---------+--------+-----------+-----------
        1 |       1 | INSERT |           |      8500
        2 |       1 | UPDATE |      8500 |      7900
(2 rows)
""", explain=r"""
- `BEFORE` trims `'  Keyboard  '` and increments `updated_at` on updates without firing extra `UPDATE` statements.
- `AFTER` checks `NEW.price IS DISTINCT FROM OLD.price` so renaming the item doesn't clutter `price_audit`.
"""),
], links=links("triggers"))

L2 = L("Trigger Guardrails, Statement Triggers and When Not to Use Triggers", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- enforce multi-row / state-machine business invariants using `BEFORE` triggers (`RAISE EXCEPTION`),
- optimize bulk operations using `WHEN (...)` trigger filters and `FOR EACH STATEMENT` triggers with transition tables,
- recognize when constraints, generated columns, or explicit procedures are better than hidden triggers.

## Guarding state transitions with `WHEN` clauses

Attaching a `WHEN (OLD.status IS DISTINCT FROM NEW.status)` condition right on `CREATE TRIGGER` avoids even invoking the PL/pgSQL function when unrelated columns are updated! Inside the guard function, `RAISE EXCEPTION` aborts the violating statement and rolls back the change cleanly.

## Real-world application and when to avoid triggers

Financial ledgers, immutable audit tables (`BEFORE UPDATE OR DELETE ... RAISE EXCEPTION 'audit table is append-only'`), and automated `updated_at` timestamps are classic trigger wins. Conversely, avoid hiding complex business workflows (like sending emails or updating 5 unrelated tables) inside implicit triggers — future engineers debugging a simple `INSERT` won't easily see why other tables mutated. Use explicit `CREATE PROCEDURE` calls for multi-table workflows and reserve triggers for **table-local invariants and auditing**.

Also keep in mind trigger firing order when a table has *multiple* triggers on the same event (`BEFORE UPDATE`): PostgreSQL executes them in **alphabetical order by trigger name**! Naming triggers consistently with prefixes such as `10_normalize` and `20_validate` guarantees deterministic execution order instead of accidental alphabetical surprises. Finally, remember that `BEFORE` row triggers run before `CHECK` and `NOT NULL` constraints are verified, making `BEFORE` ideal for trimming whitespace or supplying derived defaults before constraints validate `NEW`.
""", code=[
    C("Append-only ledger guard and order state-transition trigger", r"""
CREATE TABLE orders (
    order_id integer PRIMARY KEY,
    status   text NOT NULL CHECK (status IN ('draft', 'paid', 'shipped', 'cancelled'))
);

CREATE TABLE trigger_blocks (
    msg text NOT NULL
);

CREATE FUNCTION trg_check_order_transition() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF OLD.status = 'shipped' AND NEW.status <> 'shipped' THEN
        RAISE EXCEPTION 'cannot change shipped order % to %', OLD.order_id, NEW.status;
    END IF;
    IF OLD.status = 'cancelled' AND NEW.status = 'paid' THEN
        RAISE EXCEPTION 'cannot pay cancelled order %', OLD.order_id;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER bu_orders_status
BEFORE UPDATE ON orders
FOR EACH ROW
WHEN (OLD.status IS DISTINCT FROM NEW.status)
EXECUTE FUNCTION trg_check_order_transition();

INSERT INTO orders VALUES (1, 'draft'), (2, 'shipped');
UPDATE orders SET status = 'paid' WHERE order_id = 1;

DO $$
BEGIN
    UPDATE orders SET status = 'cancelled' WHERE order_id = 2;
EXCEPTION
    WHEN OTHERS THEN
        INSERT INTO trigger_blocks VALUES (SQLERRM);
END;
$$;

SELECT order_id, status FROM orders ORDER BY order_id;
SELECT msg FROM trigger_blocks;
""", output=r"""
 order_id | status  
----------+---------
        1 | paid
        2 | shipped
(2 rows)

                    msg                     
--------------------------------------------
 cannot change shipped order 2 to cancelled
(1 row)
""", explain=r"""
- `WHEN (OLD.status IS DISTINCT FROM NEW.status)` skips invoking the trigger unless `status` actually changed.
- Trying to cancel shipped order `2` is blocked by the trigger and captured cleanly in `trigger_blocks`.
"""),
], links=links("triggers"))

PRACTICE = L("Practice: Triggers and Audit Design", 55, r"""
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
""", code=[
    C("Solutions 1 & 2: immutable audit protection and stock-sync trigger", r"""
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
""", output=r"""
  sku  | qty 
-------+-----
 USB-1 |  10
(1 row)

 id |        note         
----+---------------------
  1 | sold 4 of USB-1
  2 | restored 4 of USB-1
(2 rows)
""", explain=r"""
- Selling `4` drops `'USB-1'` to `6`, deleting the order line restores it to `10`, and `audit_events` cannot be edited or deleted.
"""),
])

QUIZ = L("Quiz: Triggers", 20, r"""
## Learning objectives

- test your understanding of `BEFORE` vs `AFTER`, `NEW`/`OLD`/`TG_OP`, `WHEN` clauses, and trigger pitfalls.

Answer every question before checking the answer key below.
""", quiz=[
    Q("mcq", "In a `BEFORE INSERT OR UPDATE ... FOR EACH ROW` trigger, which statement applies your modifications to `NEW`?", 1,
      "`RETURN NEW;` forwards the modified `NEW` record; `RETURN NULL;` silently skips the row.",
      options=["RETURN OLD;", "RETURN NEW;", "RETURN NULL;", "RETURN TRUE;"]),
    Q("mcq", "Which trigger timing is appropriate for writing rows into an external `audit_log` table?", 2,
      "`AFTER` triggers run only after constraints and `BEFORE` triggers succeed and `NEW` is finalized.",
      options=["BEFORE INSERT", "INSTEAD OF", "AFTER INSERT OR UPDATE OR DELETE", "TRUNCATE"]),
    Q("truefalse", "In PostgreSQL, `OLD` is populated during an `INSERT` trigger.", False,
      "`OLD` is `NULL` on `INSERT` and populated on `UPDATE` and `DELETE`; `NEW` is `NULL` on `DELETE`."),
    Q("fill", "Which built-in PL/pgSQL trigger variable contains `'INSERT'`, `'UPDATE'`, or `'DELETE'`?", "TG_OP",
      "`TG_OP` identifies the triggering DML operation."),
    Q("debug", "Why does running `UPDATE my_table SET updated_at = now() WHERE id = NEW.id;` inside an `AFTER UPDATE` trigger on `my_table` fail?",
      "It triggers the `AFTER UPDATE` trigger again recursively until PostgreSQL aborts with a stack-depth error. Use a `BEFORE UPDATE` trigger and assign `NEW.updated_at := now(); RETURN NEW;`.",
      "Never issue an `UPDATE` on the same table inside its own row-level `AFTER UPDATE` trigger without a termination guard."),
    Q("truefalse", "Adding `WHEN (OLD.status IS DISTINCT FROM NEW.status)` on `CREATE TRIGGER` skips calling the trigger function when `status` did not change.", True,
      "`WHEN` filters before entering the PL/pgSQL runtime, improving bulk-update performance."),
    Q("short", "When should you use a `CHECK` constraint or `CREATE PROCEDURE` instead of a trigger?",
      "Use `CHECK` constraints for single-row column invariants (declarative, faster, impossible to bypass) and `CREATE PROCEDURE` for explicit multi-table workflows so side effects stay transparent.",
      "Reserve triggers for cross-row table invariants, timestamps, and audit logs."),
])

ASSIGN = L("Assignment: Inventory Audit & Price-Guard Triggers", 60, r"""
## Learning objectives

- combine a `BEFORE` normalization/guardrail trigger and an `AFTER` audit trigger on `catalog_items`,
- enforce business state rules (`max 50% price drop in a single update`) inside a `BEFORE UPDATE` trigger,
- verify normal updates, blocked excessive price drops, and audit trail immutability in PostgreSQL 16.

## Design notes and edge cases

Create `catalog_items` and `catalog_audit`. Attach: (1) a `BEFORE INSERT OR UPDATE` trigger that trims `title`, bumps `version`, and rejects any single price drop exceeding 50% (`NEW.price_cents < OLD.price_cents * 0.5`); (2) an `AFTER INSERT OR UPDATE OR DELETE` trigger recording price/title changes into `catalog_audit`; and (3) a `BEFORE UPDATE OR DELETE` append-only guard on `catalog_audit`.
""", assignment={
    "title": "Catalog audit & price-guard triggers",
    "brief": "Implement `BEFORE` price-drop validation, `AFTER` change auditing, and append-only audit protection on `catalog_items` and `catalog_audit`.",
    "requirements": [
        "Create `catalog_items (item_id PK, title, price_cents > 0, version integer DEFAULT 1)` and `catalog_audit (audit_id PK, item_id, op, old_price, new_price)`.",
        "`BEFORE INSERT OR UPDATE` trims `title`, increments `version` on `UPDATE`, and raises an exception if `NEW.price_cents * 2 < OLD.price_cents`.",
        "`AFTER INSERT OR UPDATE OR DELETE` logs `price_cents` changes into `catalog_audit`.",
        "`BEFORE UPDATE OR DELETE` on `catalog_audit` blocks edits/deletes with `RAISE EXCEPTION`.",
        "Test inserting 2 items, applying a valid 20% discount, catching an invalid 70% drop and an audit-delete attempt via `DO $$ ... EXCEPTION`, and printing final tables.",
    ],
    "rubric": [("Schema & clean trigger bindings", 20), ("BEFORE trim, version bump & 50% drop guard", 30),
               ("AFTER audit logging on price changes", 25), ("Append-only audit protection & exception test", 15),
               ("Deterministic queries & comments", 10)],
    "hints": ["Multiply integer cents (`NEW.price_cents * 2 < OLD.price_cents`) to avoid integer truncation bugs on odd prices!"],
    "solution": C("Catalog triggers reference solution", r"""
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
""", output=r"""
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
""", explain=r"""
- Item `1` drops validly from `10000` to `8000` (`version = 2`), while the `3000` drop and audit deletion are both blocked and logged cleanly.
"""),
})

MODULE = M("Triggers and Event-Driven Integrity", "PostgreSQL trigger functions, BEFORE vs AFTER timing, NEW/OLD/TG_OP, WHEN filters and audit trails.", [
    S("Concepts", "Trigger functions and guardrails.", [L1, L2]),
    S("Practice", "Exercises on triggers and audits.", [PRACTICE]),
    S("Assessment", "Quiz and assignment for module 12.", [QUIZ, ASSIGN]),
])
