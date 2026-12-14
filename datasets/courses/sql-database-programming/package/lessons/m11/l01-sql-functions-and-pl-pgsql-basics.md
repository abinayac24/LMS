## Learning objectives

By the end of this lesson you will be able to:

- choose between plain `LANGUAGE sql` functions (inlinable) and `LANGUAGE plpgsql` procedural functions,
- declare parameters, local variables, `IF`/`ELSIF`/`ELSE`, and `RETURN` / `RETURN NEXT` / `RETURN QUERY`,
- handle runtime errors cleanly inside PL/pgSQL `BEGIN ... EXCEPTION WHEN ... END` blocks.

## SQL functions vs PL/pgSQL functions

PostgreSQL supports multiple function languages, led by pure **`sql`** and **`plpgsql`**:
- **`LANGUAGE sql`**: contains SQL expressions/queries with zero procedural boilerplate; the PostgreSQL planner can often inline simple `sql` functions straight into outer queries!
- **`LANGUAGE plpgsql`** (PostgreSQL-specific; analogous to T-SQL in SQL Server or PL/SQL in Oracle): adds variables (`DECLARE`), conditionals (`IF`), loops (`FOR rec IN SELECT ...`), and exception handling (`EXCEPTION WHEN division_by_zero THEN ...`).

## Common mistakes

- Naming a function parameter the same as a table column (e.g., `CREATE FUNCTION f(email text) ... WHERE email = email`)! In PL/pgSQL that creates an ambiguous/always-true self-comparison! Prefix parameters (`p_email`) or qualify columns (`users.email = f.email`).
- Putting heavy row-by-row PL/pgSQL `FOR` loops where a single set-based `UPDATE` or `SELECT` would be 50x faster! Use PL/pgSQL for orchestration, validation, and control flow — keep bulk math set-based.
- Leaving `RETURN;` out at the end of a `RETURNS TABLE` / `SETOF` PL/pgSQL function — after `RETURN QUERY ...;`, execution reaches `END` cleanly, whereas scalar functions must always execute a `RETURN expr;` on every control path or raise an exception!
- Using `CREATE FUNCTION` when modifying data and expecting `COMMIT` inside the function — only `CREATE PROCEDURE` permits transaction control (`COMMIT`/`ROLLBACK`) inside PL/pgSQL.

#### Example: SQL function, PL/pgSQL RETURNS TABLE and EXCEPTION handling

```sql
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
```

Expected output:

```text
 sku |   name   | taxed_cents 
-----+----------+-------------
 B2  | Keyboard |        9350
 C3  | Dock     |       15400
(2 rows)

 ok_ratio | zero_ratio 
----------+------------
     2.50 |           
(1 row)
```

- Prefixing parameters (`p_min_cents`, `p_num`, `p_den`) avoids column-name collisions inside queries.
- `safe_ratio(10, 0)` intercepts `division_by_zero` inside `EXCEPTION` and returns `NULL` instead of aborting the query.
