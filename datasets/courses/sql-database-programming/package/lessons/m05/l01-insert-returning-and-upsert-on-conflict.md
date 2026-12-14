## Learning objectives

By the end of this lesson you will be able to:

- insert single rows, multi-row batches, and rows derived from a `SELECT` query,
- use PostgreSQL's `RETURNING` clause to retrieve generated IDs and timestamps in one round-trip,
- perform idempotent **upserts** using `INSERT ... ON CONFLICT (...) DO UPDATE / DO NOTHING`.

## Inserting data and `RETURNING`

In PostgreSQL, appending `RETURNING *` (or `RETURNING id, created_at`) to an `INSERT`, `UPDATE`, or `DELETE` immediately returns the affected rows without needing a second `SELECT` query! That eliminates race conditions and saves network round-trips.

## Upserts with `ON CONFLICT` (PostgreSQL-specific syntax)

When importing feeds or syncing counters, you often want: *"insert if new, otherwise update the existing row."* PostgreSQL provides `ON CONFLICT`:
- `ON CONFLICT (sku) DO NOTHING` — skips duplicates silently without error.
- `ON CONFLICT (sku) DO UPDATE SET qty = inventory.qty + EXCLUDED.qty` — updates the existing row using the special `EXCLUDED` virtual row holding the proposed new values.

**Dialect note:** MySQL uses `INSERT ... ON DUPLICATE KEY UPDATE ...` and SQL Server uses `MERGE`. Standard SQL also defines `MERGE` (supported in PostgreSQL 15+), while `ON CONFLICT` remains the concise idiomatic PostgreSQL choice for single-table upserts.

## Common mistakes

- Omitting column names in `INSERT INTO tbl VALUES (...)` in production code — adding a new column later breaks positional inserts! Always list columns explicitly: `INSERT INTO tbl (col1, col2) VALUES (...)`.
- Forgetting that `ON CONFLICT (col)` requires a `UNIQUE` or `PRIMARY KEY` index on `col`!
- Expecting `ON CONFLICT DO UPDATE` to fire when no conflict exists — on a brand-new row, PostgreSQL inserts the `VALUES (...)` directly and skips the `DO UPDATE` clause.

#### Example: Multi-row INSERT, RETURNING and ON CONFLICT upsert

```sql
CREATE TABLE inventory (
    item_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sku     text    NOT NULL UNIQUE,
    name    text    NOT NULL,
    qty     integer NOT NULL CHECK (qty >= 0)
);

INSERT INTO inventory (sku, name, qty)
VALUES ('A100', 'USB Cable', 10), ('B200', 'HDMI Adapter', 5)
RETURNING item_id, sku, qty;

-- Idempotent restock / upsert using EXCLUDED
INSERT INTO inventory (sku, name, qty)
VALUES ('A100', 'USB Cable', 15), ('C300', 'Webcam', 8)
ON CONFLICT (sku) DO UPDATE
SET qty = inventory.qty + EXCLUDED.qty
RETURNING item_id, sku, qty;
```

Expected output:

```text
 item_id | sku  | qty 
---------+------+-----
       1 | A100 |  10
       2 | B200 |   5
(2 rows)

 item_id | sku  | qty 
---------+------+-----
       1 | A100 |  25
       4 | C300 |   8
(2 rows)
```

- The first `INSERT ... RETURNING` reports the generated `item_id`s (`1`, `2`).
- The second statement finds `'A100'` already exists, so it adds `EXCLUDED.qty` (`15`) to `inventory.qty` (`10 -> 25`), while inserting `'C300'` cleanly.
