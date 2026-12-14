## Learning objectives

By the end of this lesson you will be able to:

- group multiple SQL statements into an atomic unit of work with `BEGIN`, `COMMIT`, and `ROLLBACK`,
- explain each letter of **ACID** (Atomicity, Consistency, Isolation, Durability),
- roll back partial steps cleanly within a transaction using `SAVEPOINT` and `ROLLBACK TO SAVEPOINT`.

## Why transactions and ACID matter

Every real-world workflow touches multiple rows or tables (debiting one account and crediting another, creating an order and decrementing stock). A **transaction** guarantees all-or-nothing execution:

- **Atomicity**: either every statement inside `BEGIN ... COMMIT` succeeds, or `ROLLBACK` undoes all of them.
- **Consistency**: transactions move the database from one valid constraint-satisfying state to another (never half-updated).
- **Isolation**: concurrent sessions do not see each other's uncommitted intermediate writes.
- **Durability**: once `COMMIT` returns, changes are flushed to PostgreSQL's Write-Ahead Log (WAL) so even a power failure cannot lose them.

Note that in PostgreSQL, **DDL statements (`CREATE TABLE`, `ALTER TABLE`, `DROP TABLE`) are also transactional**! Unlike MySQL or Oracle where DDL silently commits your current transaction, PostgreSQL lets you roll back schema migrations cleanly if a later step fails.

## Partial rollback with `SAVEPOINT`

Inside a long transaction, `SAVEPOINT sp_name;` marks a checkpoint. If a sub-step fails, `ROLLBACK TO SAVEPOINT sp_name;` discards only work since `sp_name` while keeping earlier valid changes intact inside the active transaction.

## Real-world application and common mistakes

Payment processors, booking engines, and schema migration tools rely on `BEGIN ... COMMIT` so partial crashes never corrupt multi-table invariants. A common mistake is forgetting that once *any* uncaught SQL error occurs inside an interactive `psql` transaction block, PostgreSQL enters an aborted state (`current transaction is aborted, commands ignored until end of transaction block`) until you issue `ROLLBACK` or `ROLLBACK TO SAVEPOINT`! Inside PL/pgSQL `BEGIN ... EXCEPTION` blocks, PostgreSQL automatically creates an implicit subtransaction savepoint for you.

#### Example: Atomic BEGIN/COMMIT/ROLLBACK and SAVEPOINT partial undo

```sql
CREATE TABLE seats (
    seat_no text PRIMARY KEY,
    holder  text
);

INSERT INTO seats VALUES ('1A', NULL), ('1B', NULL);

-- Failed transaction rolled back completely
BEGIN;
UPDATE seats SET holder = 'Asha' WHERE seat_no = '1A';
ROLLBACK;

-- Transaction using SAVEPOINT for partial undo
BEGIN;
UPDATE seats SET holder = 'Bilal' WHERE seat_no = '1A';
SAVEPOINT after_1a;
UPDATE seats SET holder = 'Temp' WHERE seat_no = '1B';
ROLLBACK TO SAVEPOINT after_1a;
UPDATE seats SET holder = 'Cara' WHERE seat_no = '1B';
COMMIT;

SELECT seat_no, holder FROM seats ORDER BY seat_no;
```

Expected output:

```text
 seat_no | holder 
---------+--------
 1A      | Bilal
 1B      | Cara
(2 rows)
```

- The first transaction rolls back Asha's reservation completely.
- Inside the second transaction, `ROLLBACK TO SAVEPOINT after_1a` undoes `'Temp'` on `1B` while keeping Bilal on `1A`, then assigns `'Cara'` to `1B` and commits.
