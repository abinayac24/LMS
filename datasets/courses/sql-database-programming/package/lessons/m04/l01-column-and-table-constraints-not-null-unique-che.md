## Learning objectives

By the end of this lesson you will be able to:

- enforce domain integrity directly inside PostgreSQL using `NOT NULL`, `UNIQUE`, `CHECK`, and `DEFAULT`,
- name constraints explicitly with `CONSTRAINT name ...` for readable errors and clean `ALTER TABLE` maintenance,
- distinguish column-level constraints from table-level multi-column constraints,
- compare PostgreSQL `CHECK` enforcement with older MySQL versions and SQLite quirks.

## Why enforce rules inside the database

Application validation is helpful for user experience, yet multiple services, admin scripts, and migrations often write to the same database. Putting invariants in schema constraints guarantees **zero corrupt rows** can ever slip in from any client.

| Constraint | Purpose | Example |
|---|---|---|
| `NOT NULL` | Forbids missing (`NULL`) values | `email text NOT NULL` |
| `DEFAULT expr` | Supplies a value when omitted in `INSERT` | `created_at timestamptz NOT NULL DEFAULT now()` |
| `UNIQUE` | Forbids duplicate non-null values | `UNIQUE (tenant_id, email)` |
| `CHECK (cond)` | Requires boolean condition (not `FALSE`) | `CONSTRAINT chk_price CHECK (price_cents > 0)` |

**Subtle SQL rule:** `CHECK` rejects a row only when the expression evaluates to **`FALSE`**, NOT when it evaluates to `UNKNOWN` (because of `NULL`)! Always combine `CHECK` with `NOT NULL` when `NULL` should also be forbidden.

## Dialect notes

PostgreSQL enforces `CHECK` constraints strictly on every insert and update. MySQL added real `CHECK` enforcement only in 8.0.16 (older MySQL 5.7 parsed and silently ignored `CHECK`), and SQLite allows `NULL` in `PRIMARY KEY` unless explicitly marked `NOT NULL` unless using `WITHOUT ROWID`.

## Common mistakes

- Forgetting `NOT NULL` on a `CHECK (qty > 0)` column — inserting `qty = NULL` satisfies `CHECK` because `NULL > 0` is `UNKNOWN`!
- Letting PostgreSQL auto-generate cryptic names instead of naming constraints (`CONSTRAINT chk_dates CHECK (end_date >= start_date)`).

#### Example: Table and column constraints with named CHECKs

```sql
CREATE TABLE products (
    product_id  integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sku         text    NOT NULL UNIQUE,
    name        text    NOT NULL,
    price_cents integer NOT NULL CONSTRAINT chk_price_pos CHECK (price_cents > 0),
    discount_pc integer NOT NULL DEFAULT 0 CONSTRAINT chk_disc_range CHECK (discount_pc BETWEEN 0 AND 90),
    active      boolean NOT NULL DEFAULT true
);

INSERT INTO products (sku, name, price_cents, discount_pc)
VALUES
    ('SKU-01', 'Mechanical Keyboard', 8500, 10),
    ('SKU-02', 'USB-C Hub', 4200, DEFAULT);

SELECT sku, name, price_cents, discount_pc, active
FROM products
ORDER BY sku;
```

Expected output:

```text
  sku   |        name         | price_cents | discount_pc | active 
--------+---------------------+-------------+-------------+--------
 SKU-01 | Mechanical Keyboard |        8500 |          10 | t
 SKU-02 | USB-C Hub           |        4200 |           0 | t
(2 rows)
```

- `GENERATED ALWAYS AS IDENTITY` is the SQL-standard PostgreSQL way to auto-number primary keys (equivalent to MySQL `AUTO_INCREMENT`).
- Passing `DEFAULT` for `discount_pc` or omitting `active` applies each column's `DEFAULT` expression cleanly.
