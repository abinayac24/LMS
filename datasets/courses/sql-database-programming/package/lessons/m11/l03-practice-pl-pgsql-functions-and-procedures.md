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

#### Example: Solutions 1, 3 & 5: IMMUTABLE helper, IF NOT FOUND procedure and idempotent function

```sql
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
```

Expected output:

```text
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
```

- `IF NOT FOUND` checks whether the preceding `UPDATE` matched at least one row.
