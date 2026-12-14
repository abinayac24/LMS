## Learning objectives

By the end of this practice lesson you will be able to:

- wrap multi-step updates in explicit `BEGIN ... COMMIT` / `SAVEPOINT` transactions,
- write race-free conditional `UPDATE ... WHERE qty >= needed` statements and `SKIP LOCKED` job claims,
- diagnose read-then-write lost-update race conditions and deadlock risks.

## Exercise 1 (beginner): Transactional DDL rollback

Demonstrate PostgreSQL's transactional DDL by starting `BEGIN`, creating a temporary test table, rolling back, and querying `to_regclass('tmp_test')` (`NULL`!).

## Exercise 2 (intermediate): Atomic inventory reservation

Decrement `stock` only when `qty >= requested` using `UPDATE ... WHERE sku = ... AND qty >= ... RETURNING qty` so concurrent callers can never drive `qty` negative even without `REPEATABLE READ`.

## Exercise 3 (intermediate): `SAVEPOINT` batch import with partial recovery

Import 3 rows in one transaction, placing a `SAVEPOINT` before a bad duplicate row so rolling back to the savepoint lets valid rows commit cleanly.

## Exercise 4 (debugging): Read-modify-write lost update

```sql
-- Session A & B both run:
SELECT balance FROM accounts WHERE id = 1; -- both read 100
-- Session A adds 50 -> writes 150; Session B adds 20 -> writes 120 (lost +50!)
```

Perform the increment atomically (`UPDATE accounts SET balance = balance + 50 WHERE id = 1;`), or lock the row with `SELECT ... FOR UPDATE` inside `BEGIN ... COMMIT`.

## Exercise 5 (advanced): Real-world scenario, ordered deadlock-free multi-row lock

Lock two wallet IDs in ascending ID order (`WHERE wallet_id IN (a, b) ORDER BY wallet_id FOR UPDATE`) before transferring between them.

## Self-check challenge

Test Exercise 1 and Exercise 3 inside `psql`, and inspect what happens when you issue `SELECT * FROM stock WHERE sku = 'SSD' FOR UPDATE NOWAIT;` from a second concurrent session while the first holds the row lock (`NOWAIT` fails immediately instead of waiting indefinitely, and `SKIP LOCKED` skips busy rows altogether for parallel queue workers!).

#### Example: Solutions 1, 2 & 3: transactional DDL, atomic reserve and SAVEPOINT recovery

```sql
-- Ex1: transactional DDL in PostgreSQL
BEGIN;
CREATE TABLE tmp_test (x integer);
ROLLBACK;
SELECT to_regclass('tmp_test') IS NULL AS ddl_rolled_back;

-- Ex2: atomic conditional stock decrement
CREATE TABLE stock (sku text PRIMARY KEY, qty integer NOT NULL CHECK (qty >= 0));
INSERT INTO stock VALUES ('SSD', 3);

UPDATE stock SET qty = qty - 2 WHERE sku = 'SSD' AND qty >= 2 RETURNING sku, qty;
UPDATE stock SET qty = qty - 5 WHERE sku = 'SSD' AND qty >= 5 RETURNING sku, qty; -- 0 rows affected

-- Ex3: SAVEPOINT recovery inside one transaction
CREATE TABLE members (id integer PRIMARY KEY, name text NOT NULL);
BEGIN;
INSERT INTO members VALUES (1, 'Asha');
SAVEPOINT before_dup;
INSERT INTO members VALUES (2, 'TempWrong');
ROLLBACK TO SAVEPOINT before_dup;
INSERT INTO members VALUES (2, 'Bilal');
COMMIT;

SELECT id, name FROM members ORDER BY id;
```

Expected output:

```text
 ddl_rolled_back 
-----------------
 t
(1 row)

 sku | qty 
-----+-----
 SSD |   1
(1 row)

 sku | qty 
-----+-----
(0 rows)

 id | name  
----+-------
  1 | Asha
  2 | Bilal
(2 rows)
```

- `to_regclass('tmp_test') IS NULL` proves `CREATE TABLE` rolled back cleanly.
- The second `UPDATE stock` matches 0 rows instead of throwing or overselling.
