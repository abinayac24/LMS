## Learning objectives

- combine an `IMMUTABLE` fee calculator, a `RETURNS TABLE` ledger report function, and a validated `CREATE PROCEDURE` transfer routine,
- use `SELECT ... INTO STRICT` and `EXCEPTION` handling cleanly,
- verify both valid transfers and rejected overdraft/negative-amount attempts in one script.

## Design notes and edge cases

Build `accounts` and `ledger_entries` tables. Write `calc_fee(p_cents)` (`IMMUTABLE`), `account_statement(p_acct_id)` (`RETURNS TABLE`), and `transfer_with_fee(p_from, p_to, p_cents)` (`CREATE PROCEDURE`) that deducts `p_cents + fee` from `p_from`, credits `p_cents` to `p_to`, and inserts two balanced `ledger_entries` rows (`'debit'` and `'credit'`). Test a valid transfer and catch an overdraft inside a `DO $$ ... EXCEPTION` block so the script prints clean verification results.

## Assignment: Bank transfer procedure & ledger

Implement `calc_fee`, `account_statement`, and `transfer_with_fee` over `accounts` and `ledger_entries` in PostgreSQL 16.

### Requirements

1. Create `accounts (acct_id PK, owner, balance_cents >= 0)` and `ledger_entries (entry_id PK, acct_id FK, kind CHECK ('debit'|'credit'), amount_cents > 0, note)`.
2. Write `IMMUTABLE` SQL function `calc_fee(p_cents integer)` returning `GREATEST(50, (p_cents * 1) / 100)` (1% fee, min 50 cents).
3. Write PL/pgSQL `PROCEDURE transfer_with_fee(p_from, p_to, p_cents)` using `INTO STRICT`, checking positive amount, distinct accounts, and sufficient balance (`p_cents + fee`), updating both balances and inserting ledger rows.
4. Write `RETURNS TABLE` function `account_statement(p_acct_id)` returning chronological ledger entries.
5. Execute one valid transfer and test catching an overdraft cleanly via `DO $$ ... EXCEPTION`, then query final balances and Asha's statement.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Schema & balanced ledger design | 20 |
| IMMUTABLE calc_fee & RETURNS TABLE statement | 25 |
| Validated transfer_with_fee procedure | 30 |
| Overdraft exception handling test | 15 |
| Deterministic ORDER BY & comments | 10 |

### Hints

- Lock/read `p_from` balance with `SELECT balance_cents INTO STRICT v_bal FROM accounts WHERE acct_id = p_from;`.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Bank transfer procedure reference solution

```sql
CREATE TABLE accounts (
    acct_id       integer PRIMARY KEY,
    owner         text    NOT NULL,
    balance_cents integer NOT NULL CHECK (balance_cents >= 0)
);

CREATE TABLE ledger_entries (
    entry_id     integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    acct_id      integer NOT NULL REFERENCES accounts (acct_id),
    kind         text    NOT NULL CHECK (kind IN ('debit', 'credit')),
    amount_cents integer NOT NULL CHECK (amount_cents > 0),
    note         text    NOT NULL
);

INSERT INTO accounts VALUES (1, 'Asha', 10000), (2, 'Bilal', 2500);

CREATE FUNCTION calc_fee(p_cents integer)
RETURNS integer LANGUAGE sql IMMUTABLE AS $$
    SELECT GREATEST(50, p_cents / 100);
$$;

CREATE PROCEDURE transfer_with_fee(p_from integer, p_to integer, p_cents integer)
LANGUAGE plpgsql
AS $$
DECLARE
    v_fee integer := calc_fee(p_cents);
    v_bal integer;
BEGIN
    IF p_cents <= 0 THEN RAISE EXCEPTION 'amount must be positive'; END IF;
    IF p_from = p_to THEN RAISE EXCEPTION 'cannot transfer to self'; END IF;

    SELECT balance_cents INTO STRICT v_bal FROM accounts WHERE acct_id = p_from;
    IF v_bal < p_cents + v_fee THEN
        RAISE EXCEPTION 'insufficient funds: need %, have %', p_cents + v_fee, v_bal;
    END IF;

    UPDATE accounts SET balance_cents = balance_cents - (p_cents + v_fee) WHERE acct_id = p_from;
    UPDATE accounts SET balance_cents = balance_cents + p_cents WHERE acct_id = p_to;

    INSERT INTO ledger_entries (acct_id, kind, amount_cents, note) VALUES
        (p_from, 'debit', p_cents + v_fee, 'transfer out + fee'),
        (p_to, 'credit', p_cents, 'transfer in');
END;
$$;

CREATE FUNCTION account_statement(p_acct_id integer)
RETURNS TABLE (entry_id integer, kind text, amount_cents integer, note text)
LANGUAGE sql
STABLE
AS $$
    SELECT entry_id, kind, amount_cents, note
    FROM ledger_entries
    WHERE acct_id = p_acct_id
    ORDER BY entry_id;
$$;

CALL transfer_with_fee(1, 2, 4000);

DO $$
BEGIN
    CALL transfer_with_fee(1, 2, 90000);
EXCEPTION
    WHEN OTHERS THEN
        INSERT INTO ledger_entries (acct_id, kind, amount_cents, note)
        VALUES (1, 'debit', 1, 'FAILED_TEST: ' || SQLERRM);
        DELETE FROM ledger_entries WHERE note LIKE 'FAILED_TEST:%';
END;
$$;

SELECT acct_id, owner, balance_cents FROM accounts ORDER BY acct_id;
SELECT * FROM account_statement(1);
```

Expected output:

```text
 acct_id | owner | balance_cents 
---------+-------+---------------
       1 | Asha  |          5950
       2 | Bilal |          6500
(2 rows)

 entry_id | kind  | amount_cents |        note        
----------+-------+--------------+--------------------
        1 | debit |         4050 | transfer out + fee
(1 row)
```

- Transferring `4000` incurs a `50`-cent minimum fee (`calc_fee(4000) = 50`), leaving Asha with `5950` and Bilal with `6500`.
- The attempted `90000` transfer raises an exception and leaves balances unchanged.
