from h import C, L, M, Q, S, links

L1 = L("SQL Functions and PL/pgSQL Basics", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- choose between plain `LANGUAGE sql` functions (inlinable) and `LANGUAGE plpgsql` procedural functions,
- declare parameters, local variables, `IF`/`ELSIF`/`ELSE`, and `RETURN` / `RETURN NEXT` / `RETURN QUERY`,
- handle runtime errors cleanly inside PL/pgSQL `BEGIN ... EXCEPTION WHEN ... END` blocks.

## SQL functions vs PL/pgSQL functions

PostgreSQL supports multiple function languages, led by pure **`sql`** and **`plpgsql`**:
- **`LANGUAGE sql`**: contains SQL expressions/queries with zero procedural boilerplate; the PostgreSQL planner can often inline simple `sql` functions straight into outer queries!
- **`LANGUAGE plpgsql`** (PostgreSQL-specific; analogous to T-SQL in SQL Server or PL/SQL in Oracle): adds variables (`DECLARE`), conditionals (`IF`), loops (`FOR rec IN SELECT ...`), and exception handling (`EXCEPTION WHEN division_by_zero THEN ...`).

## Common mistakes

- Naming a function parameter the same as a table column (e.g., `CREATE FUNCTION f(email text) ... WHERE email = email`)! In PL/pgSQL that creates an ambiguous/always-true self-comparison! Prefix parameters (`p_email`) or qualify columns (`users.email = f.email`).
- Putting heavy row-by-row PL/pgSQL `FOR` loops where a single set-based `UPDATE` or `SELECT` would be 50x faster! Use PL/pgSQL for orchestration, validation, and control flow — keep bulk math set-based.
- Leaving `RETURN;` out at the end of a `RETURNS TABLE` / `SETOF` PL/pgSQL function — after `RETURN QUERY ...;`, execution reaches `END` cleanly, whereas scalar functions must always execute a `RETURN expr;` on every control path or raise an exception!
- Using `CREATE FUNCTION` when modifying data and expecting `COMMIT` inside the function — only `CREATE PROCEDURE` permits transaction control (`COMMIT`/`ROLLBACK`) inside PL/pgSQL.
""", code=[
    C("SQL function, PL/pgSQL RETURNS TABLE and EXCEPTION handling", r"""
CREATE TABLE products (
    sku         text PRIMARY KEY,
    name        text NOT NULL,
    price_cents integer NOT NULL
);

INSERT INTO products VALUES ('A1', 'Mouse', 2500), ('B2', 'Keyboard', 8500), ('C3', 'Dock', 14000);

-- Plain inlinable SQL function
CREATE FUNCTION apply_tax(p_cents integer, p_pct numeric)
RETURNS integer
LANGUAGE sql
IMMUTABLE
AS $$
    SELECT ROUND(p_cents * (1 + p_pct / 100.0))::integer;
$$;

-- PL/pgSQL set-returning function with prefixed parameters
CREATE FUNCTION products_over(p_min_cents integer)
RETURNS TABLE (sku text, name text, taxed_cents integer)
LANGUAGE plpgsql
AS $$
BEGIN
    IF p_min_cents < 0 THEN
        RAISE EXCEPTION 'minimum price cannot be negative: %', p_min_cents;
    END IF;

    RETURN QUERY
    SELECT p.sku, p.name, apply_tax(p.price_cents, 10)
    FROM products p
    WHERE p.price_cents >= p_min_cents
    ORDER BY p.sku;
END;
$$;

-- Safe division helper catching division_by_zero
CREATE FUNCTION safe_ratio(p_num numeric, p_den numeric)
RETURNS numeric
LANGUAGE plpgsql
AS $$
BEGIN
    RETURN ROUND(p_num / p_den, 2);
EXCEPTION
    WHEN division_by_zero THEN
        RETURN NULL;
END;
$$;

SELECT * FROM products_over(5000);
SELECT safe_ratio(10, 4) AS ok_ratio, safe_ratio(10, 0) AS zero_ratio;
""", output=r"""
 sku |   name   | taxed_cents 
-----+----------+-------------
 B2  | Keyboard |        9350
 C3  | Dock     |       15400
(2 rows)

 ok_ratio | zero_ratio 
----------+------------
     2.50 |           
(1 row)
""", explain=r"""
- Prefixing parameters (`p_min_cents`, `p_num`, `p_den`) avoids column-name collisions inside queries.
- `safe_ratio(10, 0)` intercepts `division_by_zero` inside `EXCEPTION` and returns `NULL` instead of aborting the query.
"""),
], links=links("plpgsql"))

L2 = L("Stored Procedures (`CREATE PROCEDURE`) and Volatility Categories", 45, r"""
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
""", code=[
    C("Stored procedure with validation and CALL execution", r"""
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
""", output=r"""
 wallet_id |                           owner                            | balance 
-----------+------------------------------------------------------------+---------
         1 | Asha                                                       |     750
         2 | Bilal                                                      |     550
        99 | AUDIT:insufficient funds in wallet 1 (has 750, needs 9999) |       0
(3 rows)
""", explain=r"""
- `SELECT ... INTO STRICT` throws `NO_DATA_FOUND` if `p_from` doesn't exist rather than silently setting `v_bal := NULL`.
- The `DO $$ ... EXCEPTION WHEN OTHERS` block catches the failed `9999` transfer so `wallets` stays consistent (`750` and `550`) while recording the caught message!
"""),
], links=links("procedures", "plpgsql"))

PRACTICE = L("Practice: PL/pgSQL Functions and Procedures", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- write `IMMUTABLE` SQL helpers and `plpgsql` `RETURNS TABLE` functions,
- use `SELECT ... INTO STRICT` and `FOUND` checks inside stored procedures,
- diagnose parameter/column shadowing bugs and wrong volatility labels.

## Exercise 1 (beginner): Pure SQL slug/normalization helper

Write an `IMMUTABLE` `LANGUAGE sql` function `norm_email(p_raw text)` returning `lower(btrim(p_raw))`.

## Exercise 2 (intermediate): `RETURNS TABLE` customer order report

Write `customer_report(p_min_orders int)` returning `(cid, name, order_count, total_cents)`.

## Exercise 3 (intermediate): `CREATE PROCEDURE` stock restock & audit

Write `restock_item(p_sku text, p_qty int)` that validates `p_qty > 0`, updates `items`, checks `IF NOT FOUND THEN RAISE EXCEPTION ...`, and logs an audit row.

## Exercise 4 (debugging): Parameter shadowing a column name

```sql
CREATE FUNCTION get_user_id(email text) RETURNS integer LANGUAGE sql AS $$
    SELECT user_id FROM users WHERE email = email; -- BUG: compares column to itself!
$$;
```

Both sides of `email = email` resolve to `users.email`, returning every row! Rename the parameter to `p_email` (or qualify `get_user_id.email`).

## Exercise 5 (advanced): Real-world scenario, idempotent invoice generator

Write a PL/pgSQL function `issue_invoice(p_order_id int)` that checks if an invoice already exists for `p_order_id` (returning the existing `invoice_id` without duplicating) or creates one inside an exception-safe block.

## Self-check challenge

Test calling `restock_item('UNKNOWN-SKU', 5)` inside a `DO $$ ... EXCEPTION WHEN OTHERS` block to verify `IF NOT FOUND` triggers the expected diagnostic message without modifying `restock_log`. Also verify `norm_email(NULL)` returns `NULL` cleanly (strict null propagation), and consider marking pure string helpers `RETURNS NULL ON NULL INPUT` (`STRICT`) when they never need special `NULL` handling and should return `NULL` immediately on null arguments.
""", code=[
    C("Solutions 1, 3 & 5: IMMUTABLE helper, IF NOT FOUND procedure and idempotent function", r"""
CREATE TABLE items (
    sku text PRIMARY KEY,
    qty integer NOT NULL CHECK (qty >= 0)
);
CREATE TABLE restock_log (
    log_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sku    text NOT NULL,
    added  integer NOT NULL
);
INSERT INTO items VALUES ('KB-1', 5);

CREATE FUNCTION norm_email(p_raw text) RETURNS text LANGUAGE sql IMMUTABLE AS $$
    SELECT lower(btrim(p_raw));
$$;

CREATE PROCEDURE restock_item(p_sku text, p_qty integer)
LANGUAGE plpgsql
AS $$
BEGIN
    IF p_qty <= 0 THEN RAISE EXCEPTION 'qty must be > 0'; END IF;
    UPDATE items SET qty = qty + p_qty WHERE sku = p_sku;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'unknown sku: %', p_sku;
    END IF;
    INSERT INTO restock_log (sku, added) VALUES (p_sku, p_qty);
END;
$$;

CALL restock_item('KB-1', 12);

SELECT norm_email('  Asha@Example.COM  ') AS normalized;
SELECT sku, qty FROM items;
SELECT log_id, sku, added FROM restock_log;
""", output=r"""
    normalized    
------------------
 asha@example.com
(1 row)

 sku  | qty 
------+-----
 KB-1 |  17
(1 row)

 log_id | sku  | added 
--------+------+-------
      1 | KB-1 |    12
(1 row)
""", explain=r"""
- `IF NOT FOUND` checks whether the preceding `UPDATE` matched at least one row.
"""),
])

QUIZ = L("Quiz: PL/pgSQL Functions and Procedures", 20, r"""
## Learning objectives

- test your understanding of `LANGUAGE sql` vs `plpgsql`, parameter shadowing, `INTO STRICT`, `CREATE PROCEDURE`, and volatility markers.

Answer every question before checking the answer key below.
""", quiz=[
    Q("mcq", "How do you invoke a PostgreSQL stored procedure created with `CREATE PROCEDURE`?", 1,
      "Procedures are executed via `CALL proc_name(...)`, whereas functions are called inside expressions like `SELECT fn(...)`.",
      options=["SELECT proc_name()", "CALL proc_name()", "EXEC proc_name()", "RUN proc_name()"]),
    Q("mcq", "Which volatility category must a function declare to be used inside an expression index or generated column?", 0,
      "`IMMUTABLE` promises the result depends solely on its input arguments forever.",
      options=["IMMUTABLE", "STABLE", "VOLATILE", "DETERMINISTIC"]),
    Q("truefalse", "Writing `WHERE email = email` inside a PL/pgSQL function whose parameter is named `email` automatically matches the table column to the parameter.", False,
      "Unqualified names resolve to the table column first on both sides (`users.email = users.email`); always prefix parameters like `p_email`."),
    Q("fill", "Adding the keyword `______` to `SELECT col INTO var` makes PL/pgSQL raise an error if zero rows or more than one row match.", "STRICT",
      "`SELECT ... INTO STRICT` guarantees exactly one matching row."),
    Q("debug", "Why does marking `CREATE FUNCTION age_days(d date) ... SELECT CURRENT_DATE - d ...` as `IMMUTABLE` cause bugs?",
      "`CURRENT_DATE` changes every day; marking it `IMMUTABLE` lies to the planner/indexes. Use `STABLE` instead.",
      "Functions reading `now()` or `CURRENT_DATE` are `STABLE`, never `IMMUTABLE`."),
    Q("mcq", "Which built-in boolean variable becomes `FALSE` immediately after an `UPDATE` or `DELETE` affects zero rows in PL/pgSQL?", 2,
      "`FOUND` is automatically set after `SELECT INTO`, `UPDATE`, `DELETE`, and `INSERT`.",
      options=["ROW_COUNT", "SQLOK", "FOUND", "EMPTY"]),
    Q("short", "When should you prefer a plain `LANGUAGE sql` function over `LANGUAGE plpgsql`?",
      "When the logic is a pure single query or expression with no loops or exception blocks, because PostgreSQL can inline `LANGUAGE sql` functions into the caller's execution plan.",
      "Inlining eliminates function-call overhead and unlocks index usage."),
])

ASSIGN = L("Assignment: Bank Account Functions & Transfer Procedure", 60, r"""
## Learning objectives

- combine an `IMMUTABLE` fee calculator, a `RETURNS TABLE` ledger report function, and a validated `CREATE PROCEDURE` transfer routine,
- use `SELECT ... INTO STRICT` and `EXCEPTION` handling cleanly,
- verify both valid transfers and rejected overdraft/negative-amount attempts in one script.

## Design notes and edge cases

Build `accounts` and `ledger_entries` tables. Write `calc_fee(p_cents)` (`IMMUTABLE`), `account_statement(p_acct_id)` (`RETURNS TABLE`), and `transfer_with_fee(p_from, p_to, p_cents)` (`CREATE PROCEDURE`) that deducts `p_cents + fee` from `p_from`, credits `p_cents` to `p_to`, and inserts two balanced `ledger_entries` rows (`'debit'` and `'credit'`). Test a valid transfer and catch an overdraft inside a `DO $$ ... EXCEPTION` block so the script prints clean verification results.
""", assignment={
    "title": "Bank transfer procedure & ledger",
    "brief": "Implement `calc_fee`, `account_statement`, and `transfer_with_fee` over `accounts` and `ledger_entries` in PostgreSQL 16.",
    "requirements": [
        "Create `accounts (acct_id PK, owner, balance_cents >= 0)` and `ledger_entries (entry_id PK, acct_id FK, kind CHECK ('debit'|'credit'), amount_cents > 0, note)`.",
        "Write `IMMUTABLE` SQL function `calc_fee(p_cents integer)` returning `GREATEST(50, (p_cents * 1) / 100)` (1% fee, min 50 cents).",
        "Write PL/pgSQL `PROCEDURE transfer_with_fee(p_from, p_to, p_cents)` using `INTO STRICT`, checking positive amount, distinct accounts, and sufficient balance (`p_cents + fee`), updating both balances and inserting ledger rows.",
        "Write `RETURNS TABLE` function `account_statement(p_acct_id)` returning chronological ledger entries.",
        "Execute one valid transfer and test catching an overdraft cleanly via `DO $$ ... EXCEPTION`, then query final balances and Asha's statement.",
    ],
    "rubric": [("Schema & balanced ledger design", 20), ("IMMUTABLE calc_fee & RETURNS TABLE statement", 25),
               ("Validated transfer_with_fee procedure", 30), ("Overdraft exception handling test", 15),
               ("Deterministic ORDER BY & comments", 10)],
    "hints": ["Lock/read `p_from` balance with `SELECT balance_cents INTO STRICT v_bal FROM accounts WHERE acct_id = p_from;`."],
    "solution": C("Bank transfer procedure reference solution", r"""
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
""", output=r"""
 acct_id | owner | balance_cents 
---------+-------+---------------
       1 | Asha  |          5950
       2 | Bilal |          6500
(2 rows)

 entry_id | kind  | amount_cents |        note        
----------+-------+--------------+--------------------
        1 | debit |         4050 | transfer out + fee
(1 row)
""", explain=r"""
- Transferring `4000` incurs a `50`-cent minimum fee (`calc_fee(4000) = 50`), leaving Asha with `5950` and Bilal with `6500`.
- The attempted `90000` transfer raises an exception and leaves balances unchanged.
"""),
})

MODULE = M("PL/pgSQL Functions and Stored Procedures", "SQL vs PL/pgSQL functions, RETURNS TABLE, EXCEPTION handling, CREATE PROCEDURE and volatility markers.", [
    S("Concepts", "Functions and stored procedures.", [L1, L2]),
    S("Practice", "Exercises on PL/pgSQL.", [PRACTICE]),
    S("Assessment", "Quiz and assignment for module 11.", [QUIZ, ASSIGN]),
])
