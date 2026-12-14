## Learning objectives

By the end of this lesson you will be able to:

- choose cleanly between normalized schemas and deliberate **denormalization** (caching summaries, materialized views, generated columns),
- use PostgreSQL **generated columns** (`GENERATED ALWAYS AS (...) STORED`) and `jsonb` selectively without breaking relational integrity,
- model audit timestamps, soft deletes, and polymorphic/subtype patterns cleanly.

## When deliberate denormalization makes sense

Start with a clean 3NF schema. Only denormalize when **measured query benchmarks** show an unavoidable bottleneck (such as scanning 50 million `order_items` rows on every page load to display `order_count` or `total_cents`). Safe ways to denormalize in PostgreSQL:
1. **Materialized views** (`REFRESH MATERIALIZED VIEW`) for analytical dashboards.
2. **Stored generated columns** (`total_cents integer GENERATED ALWAYS AS (qty * unit_price_cents) STORED`) — always in sync, zero trigger bugs!
3. **Summary columns** maintained transactionally by stored procedures or triggers.

## Using `jsonb` wisely in PostgreSQL

PostgreSQL's `jsonb` type is brilliant for sparse, schema-flexible metadata (like third-party webhook payloads or custom product attributes such as `{"wattage": 65, "ports": 4}`). Never shove core relational foreign keys (`customer_id`, `order_id`, `status`) inside `jsonb` — keep core keys as typed columns with `FOREIGN KEY` and `CHECK` constraints!

## Real-world application and common mistakes

SaaS applications keep billing, auth, and core entities strictly in 3NF tables while storing optional user UI preferences or integration metadata in a `jsonb` column indexed with GIN. Beware of soft deletes (`deleted_at timestamptz`): unique constraints like `UNIQUE (email)` block re-registering deleted emails unless you use a **partial unique index**: `CREATE UNIQUE INDEX uq_active_email ON users (email) WHERE deleted_at IS NULL;`!

#### Example: Generated column, partial unique index for soft-delete and jsonb metadata

```sql
CREATE TABLE users (
    user_id    integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    email      text NOT NULL,
    prefs      jsonb NOT NULL DEFAULT '{}'::jsonb,
    deleted_at timestamptz
);

-- Allow re-registering an email once the previous row was soft-deleted
CREATE UNIQUE INDEX uq_users_active_email ON users (email) WHERE deleted_at IS NULL;

CREATE TABLE invoice_lines (
    line_id    integer PRIMARY KEY,
    qty        integer NOT NULL CHECK (qty > 0),
    unit_cents integer NOT NULL CHECK (unit_cents > 0),
    line_cents integer GENERATED ALWAYS AS (qty * unit_cents) STORED
);

INSERT INTO users (email, prefs) VALUES ('asha@app.test', '{"theme": "dark"}');
UPDATE users SET deleted_at = now() WHERE email = 'asha@app.test';
INSERT INTO users (email, prefs) VALUES ('asha@app.test', '{"theme": "light"}'); -- succeeds!

INSERT INTO invoice_lines (line_id, qty, unit_cents) VALUES (1, 3, 1500), (2, 2, 4200);

SELECT user_id, email, prefs->>'theme' AS theme, deleted_at IS NOT NULL AS is_deleted
FROM users ORDER BY user_id;
SELECT line_id, qty, unit_cents, line_cents FROM invoice_lines ORDER BY line_id;
```

Expected output:

```text
 user_id |     email     | theme | is_deleted 
---------+---------------+-------+------------
       1 | asha@app.test | dark  | t
       2 | asha@app.test | light | f
(2 rows)

 line_id | qty | unit_cents | line_cents 
---------+-----+------------+------------
       1 |   3 |       1500 |       4500
       2 |   2 |       4200 |       8400
(2 rows)
```

- `uq_users_active_email` enforces uniqueness only among active (`deleted_at IS NULL`) rows, solving the classic soft-delete re-registration bug!
- `line_cents` is computed and persisted automatically via `GENERATED ALWAYS AS (...) STORED`.
