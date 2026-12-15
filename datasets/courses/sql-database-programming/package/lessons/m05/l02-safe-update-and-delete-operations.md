## Learning objectives

By the end of this lesson you will be able to:

- update specific columns cleanly with `UPDATE ... SET ... WHERE ...`,
- use `UPDATE ... FROM` (PostgreSQL join update) to synchronize values from another table,
- delete rows safely with `DELETE ... WHERE` / `USING` and understand `DELETE` vs `TRUNCATE`.

## Updating and deleting safely

Never run `UPDATE` or `DELETE` without a `WHERE` clause unless you intentionally want to modify **every single row** in the table! A practical habit in interactive `psql` sessions is running `SELECT * FROM tbl WHERE ...;` first to preview the exact rows, or wrapping destructive changes in `BEGIN; ... ROLLBACK;` before `COMMIT;`.

PostgreSQL extends standard `UPDATE` and `DELETE` with `FROM` and `USING` so you can join against another table directly:

```sql
UPDATE products p
SET price_cents = p.price_cents + adj.delta
FROM price_adjustments adj
WHERE p.sku = adj.sku;
```

## Real-world application and common mistakes

Inventory adjustments, bulk status transitions (marking stale `'pending'` orders `'expired'`), and GDPR user deletions use `UPDATE`/`DELETE` with `RETURNING` to log exactly which IDs changed. Using `UPDATE ... FROM` avoids slow row-by-row loops in application code by applying all price adjustments in a single set-based join pass.

Remember: `TRUNCATE TABLE t` empties a table almost instantly by deallocating storage pages rather than scanning row-by-row, and does not fire row-level `DELETE` triggers! Note also that `TRUNCATE` acquires an `ACCESS EXCLUSIVE` table lock and requires `RESTART IDENTITY` if you also want identity sequences reset back to `1`, or `CASCADE` if foreign keys reference the truncated table. In multi-user applications, avoid `TRUNCATE` unless running controlled maintenance or test resets, because `ACCESS EXCLUSIVE` blocks concurrent `SELECT` queries until `TRUNCATE` commits! Always confirm table dependencies before running `TRUNCATE ... CASCADE` in shared environments.

#### Example: UPDATE FROM, DELETE RETURNING and conditional updates

```sql
CREATE TABLE accounts (
    acct_id integer PRIMARY KEY,
    owner   text    NOT NULL,
    tier    text    NOT NULL,
    balance integer NOT NULL
);

CREATE TABLE bonuses (
    tier  text PRIMARY KEY,
    bonus integer NOT NULL
);

INSERT INTO accounts VALUES (1, 'Asha', 'gold', 1000), (2, 'Bilal', 'silver', 400), (3, 'Cara', 'closed', 0);
INSERT INTO bonuses VALUES ('gold', 250), ('silver', 50);

UPDATE accounts a
SET balance = a.balance + b.bonus
FROM bonuses b
WHERE a.tier = b.tier
RETURNING a.acct_id, a.owner, a.balance;

DELETE FROM accounts
WHERE tier = 'closed'
RETURNING acct_id, owner;

SELECT acct_id, owner, tier, balance FROM accounts ORDER BY acct_id;
```

Expected output:

```text
 acct_id | owner | balance 
---------+-------+---------
       1 | Asha  |    1250
       2 | Bilal |     450
(2 rows)

 acct_id | owner 
---------+-------
       3 | Cara
(1 row)

 acct_id | owner |  tier  | balance 
---------+-------+--------+---------
       1 | Asha  | gold   |    1250
       2 | Bilal | silver |     450
(2 rows)
```

- `UPDATE ... FROM` joins `accounts` with `bonuses` by `tier` and returns the updated balances immediately.
- `DELETE ... RETURNING` deletes the `'closed'` account and echoes the removed row for audit logs.
