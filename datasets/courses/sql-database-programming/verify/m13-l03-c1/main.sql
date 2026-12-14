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
