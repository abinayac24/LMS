## Learning objectives

By the end of this lesson you will be able to:

- apply the principle of least privilege using PostgreSQL `ROLE`s, `GRANT`, and `REVOKE`,
- explain how **SQL injection** happens and why **parameterized queries** (`$1, $2`) eliminate it completely,
- plan reliable backups and logical/physical restores using `pg_dump` and `pg_restore`.

## Roles and least privilege

Never connect your web application to PostgreSQL as the `postgres` superuser! Create a dedicated application role granted only `SELECT, INSERT, UPDATE, DELETE` on application tables (never `DROP`, `TRUNCATE`, or `ALTER` in runtime app credentials), and separate read-only analyst roles granted only `SELECT` on specific reporting views.

## Preventing SQL injection

SQL injection occurs when untrusted user input is concatenated directly into a SQL string (`"SELECT * FROM users WHERE name = '" + input + "'"`). Passing `' OR '1'='1` hijacks the query syntax!
- Always use **parameterized queries / prepared statements** (`PREPARE q (text) AS SELECT ... WHERE name = $1; EXECUTE q(...)` in SQL, or `$1` / `%s` driver placeholders in application code). Parameters are sent separately from SQL syntax and can never alter query structure.
- Inside dynamic PL/pgSQL (`EXECUTE ...`), never concatenate identifiers or literals directly — always use `format('SELECT * FROM %I WHERE id = $1', p_table) USING p_id` (`%I` quotes identifiers, `%L` quotes literals).

## Backups (`pg_dump` / `pg_restore`)

Use `pg_dump -Fc -d mydb -f backup.dump` for portable compressed custom-format backups and `pg_restore -d target_db backup.dump` to restore — and regularly test restoring backups into a staging database, because an untested backup is not a backup! For point-in-time recovery (PITR) on busy production systems, pair `pg_basebackup` physical snapshots with continuous WAL archiving (`archive_mode = on`). Finally, remember `REVOKE ALL ON SCHEMA public FROM PUBLIC;` on shared servers when tightening role boundaries.

#### Example: Least-privilege role demo and safe parameterized PREPARE / EXECUTE

```sql
CREATE TABLE customers (
    cid    integer PRIMARY KEY,
    name   text NOT NULL,
    secret text NOT NULL
);

INSERT INTO customers VALUES (1, 'Asha', 'tok_aaa'), (2, 'Bilal', 'tok_bbb');

CREATE VIEW v_customer_names AS SELECT cid, name FROM customers;

-- Parameterized prepared statement prevents SQL injection completely
PREPARE find_customer (text) AS
    SELECT cid, name FROM v_customer_names WHERE name = $1;

EXECUTE find_customer('Asha');
EXECUTE find_customer(''' OR ''1''=''1'); -- safely treated as literal string, returns 0 rows!

DEALLOCATE find_customer;
```

Expected output:

```text
 cid | name 
-----+------
   1 | Asha
(1 row)

 cid | name 
-----+------
(0 rows)
```

- Passing `"' OR '1'='1"` as parameter `$1` matches zero rows because PostgreSQL treats `$1` strictly as a data value, never SQL syntax.
