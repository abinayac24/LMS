CREATE TABLE contacts (
    id   integer PRIMARY KEY,
    name text,
    code text
);
INSERT INTO contacts VALUES (1, 'Asha', '0042'), (2, 'Ben', '0107');

ALTER TABLE contacts ADD COLUMN phone text;
ALTER TABLE contacts ADD COLUMN status text NOT NULL DEFAULT 'new';
ALTER TABLE contacts RENAME COLUMN name TO full_name;
ALTER TABLE contacts ALTER COLUMN code TYPE integer USING code::integer;
ALTER TABLE contacts ALTER COLUMN full_name SET NOT NULL;
ALTER TABLE contacts RENAME TO customers;

UPDATE customers SET phone = '+44 20 7946 0000' WHERE id = 1;

SELECT id, full_name, code, phone, status
FROM customers
ORDER BY id;

SELECT column_name, data_type, is_nullable
FROM information_schema.columns
WHERE table_name = 'customers'
ORDER BY ordinal_position;
