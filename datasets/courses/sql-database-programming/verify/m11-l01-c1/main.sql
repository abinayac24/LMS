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
