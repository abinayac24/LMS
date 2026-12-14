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
