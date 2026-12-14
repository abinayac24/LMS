CREATE SCHEMA sales;

CREATE TABLE sales.customers (
    customer_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name        text    NOT NULL,
    country     text    NOT NULL DEFAULT 'India',
    is_active   boolean NOT NULL DEFAULT true
);

-- customer_id, country and is_active are filled in by the database.
INSERT INTO sales.customers (name) VALUES ('Asha Rao'), ('Ben Okafor');
INSERT INTO sales.customers (name, country) VALUES ('Carla Diaz', 'Spain');

SELECT customer_id, name, country, is_active
FROM sales.customers
ORDER BY customer_id;

-- Describe the table from the standard catalogue.
SELECT column_name, data_type, is_nullable, column_default
FROM information_schema.columns
WHERE table_schema = 'sales' AND table_name = 'customers'
ORDER BY ordinal_position;
