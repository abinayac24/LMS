## Learning objectives

By the end of this lesson you will be able to:

- explain the difference between a PostgreSQL **function** (`SELECT fn()`) and a **stored procedure** (`CALL proc()`),
- write a multi-step `CREATE PROCEDURE` with validation and `COMMIT`/`ROLLBACK` control,
- tag functions accurately as `IMMUTABLE`, `STABLE`, or `VOLATILE` so query optimization and indexes work safely.

## Functions vs Procedures in PostgreSQL 16

| Feature | Function (`CREATE FUNCTION`) | Procedure (`CREATE PROCEDURE`) |
|---|---|---|
| How invoked | Inside `SELECT`, `WHERE`, `DEFAULT`, etc. | Standalone `CALL proc_name(...)` |
| Return value | Must return a value, `TABLE`, or `void` | No return value (supports `INOUT` parameters) |
| Transaction control | **Cannot** `COMMIT` or `ROLLBACK` inside | **Can** `COMMIT` / `ROLLBACK` between steps (outside explicit txn blocks) |

## Volatility markers (`IMMUTABLE`, `STABLE`, `VOLATILE`)

- **`IMMUTABLE`**: always returns the exact same output for the same inputs forever (e.g., `apply_tax(cents, pct)`). Required to use a function inside an **expression index** or generated column!
- **`STABLE`**: returns the same result within a single statement (`now()`, `CURRENT_DATE`), cannot modify the database.
- **`VOLATILE`** (default): may return different results across calls (`random()`, `nextval()`, or functions performing `INSERT`/`UPDATE`).

## Real-world application and common mistakes

Banking transfers, batch archival jobs, and multi-step onboarding workflows belong in stored procedures (`CALL transfer_funds(1, 2, 500)`). Never mark a function `IMMUTABLE` if it reads a table or calls `now()` — PostgreSQL will cache stale values or build broken indexes! Conversely, marking a genuinely pure calculation `IMMUTABLE` unlocks functional indexes and constant-folding by the query planner. When debugging PL/pgSQL exceptions, inspect `SQLSTATE` (error code) and `SQLERRM` (message) inside `EXCEPTION` handlers so you distinguish expected domain errors from unexpected system errors.

#### Example: Stored procedure with validation and CALL execution

```sql
CREATE TABLE wallets (
    wallet_id integer PRIMARY KEY,
    owner     text    NOT NULL,
    balance   integer NOT NULL CHECK (balance >= 0)
);

INSERT INTO wallets VALUES (1, 'Asha', 1000), (2, 'Bilal', 300);

CREATE PROCEDURE transfer_funds(p_from integer, p_to integer, p_amount integer)
LANGUAGE plpgsql
AS $$
DECLARE
    v_bal integer;
BEGIN
    IF p_amount <= 0 THEN
        RAISE EXCEPTION 'transfer amount must be positive';
    END IF;
    IF p_from = p_to THEN
        RAISE EXCEPTION 'source and destination wallets must differ';
    END IF;

    SELECT balance INTO STRICT v_bal FROM wallets WHERE wallet_id = p_from;
    IF v_bal < p_amount THEN
        RAISE EXCEPTION 'insufficient funds in wallet % (has %, needs %)', p_from, v_bal, p_amount;
    END IF;

    UPDATE wallets SET balance = balance - p_amount WHERE wallet_id = p_from;
    UPDATE wallets SET balance = balance + p_amount WHERE wallet_id = p_to;
END;
$$;

CALL transfer_funds(1, 2, 250);

-- Demonstrate catching procedure failure cleanly in an anonymous DO block
DO $$
BEGIN
    CALL transfer_funds(1, 2, 9999);
EXCEPTION
    WHEN OTHERS THEN
        INSERT INTO wallets VALUES (99, 'AUDIT:' || SQLERRM, 0);
END;
$$;

SELECT wallet_id, owner, balance FROM wallets ORDER BY wallet_id;
```

Expected output:

```text
 wallet_id |                           owner                            | balance 
-----------+------------------------------------------------------------+---------
         1 | Asha                                                       |     750
         2 | Bilal                                                      |     550
        99 | AUDIT:insufficient funds in wallet 1 (has 750, needs 9999) |       0
(3 rows)
```

- `SELECT ... INTO STRICT` throws `NO_DATA_FOUND` if `p_from` doesn't exist rather than silently setting `v_bal := NULL`.
- The `DO $$ ... EXCEPTION WHEN OTHERS` block catches the failed `9999` transfer so `wallets` stays consistent (`750` and `550`) while recording the caught message!
