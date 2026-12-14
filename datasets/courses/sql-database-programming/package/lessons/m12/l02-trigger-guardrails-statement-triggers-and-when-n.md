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

#### Example: Append-only ledger guard and order state-transition trigger

```sql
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
```

Expected output:

```text
 order_id | status  
----------+---------
        1 | paid
        2 | shipped
(2 rows)

                    msg                     
--------------------------------------------
 cannot change shipped order 2 to cancelled
(1 row)
```

- `WHEN (OLD.status IS DISTINCT FROM NEW.status)` skips invoking the trigger unless `status` actually changed.
- Trying to cancel shipped order `2` is blocked by the trigger and captured cleanly in `trigger_blocks`.
