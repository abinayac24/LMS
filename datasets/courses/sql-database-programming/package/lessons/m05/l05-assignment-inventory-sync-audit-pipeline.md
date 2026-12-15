## Learning objectives

- combine `INSERT ... RETURNING`, `ON CONFLICT DO UPDATE`, `UPDATE ... FROM`, and `DELETE ... RETURNING` in a single reproducible script,
- filter unchanged rows during upsert using `IS DISTINCT FROM`,
- produce clear before/after reports ordered deterministically.

## Design notes and edge cases

Build `stock` and `incoming_shipment` tables. Upsert incoming shipments so existing SKUs increment `qty` and update `unit_cents` only when changed, mark zero-quantity discontinued items for archival using `DELETE ... RETURNING` into `discontinued_stock`, and print the final active and discontinued inventory tables sorted cleanly by SKU so automated verification stays deterministic.

## Assignment: Inventory sync and archival

Write a PostgreSQL 16 script that upserts a shipment feed into `stock`, applies promotional discounts via `UPDATE ... FROM`, and moves discontinued zero-stock rows to an archive table via a `DELETE ... RETURNING` CTE.

### Requirements

1. Create `stock (sku text PRIMARY KEY, name text NOT NULL, qty integer NOT NULL CHECK (qty >= 0), unit_cents integer NOT NULL CHECK (unit_cents > 0), discontinued boolean NOT NULL DEFAULT false)`.
2. Insert 3 initial items and apply a `shipment` batch using `INSERT ... ON CONFLICT (sku) DO UPDATE`.
3. Apply category/SKU price adjustments from a `discounts` table using `UPDATE ... FROM`.
4. Atomically move rows where `qty = 0 AND discontinued = true` into `archived_stock` via a `WITH ... DELETE ... RETURNING` CTE.
5. Print both `stock` and `archived_stock` sorted by `sku`.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Schema & constraints | 20 |
| Idempotent ON CONFLICT upsert | 25 |
| UPDATE ... FROM pricing update | 20 |
| CTE DELETE RETURNING archival | 25 |
| Sorted output & comments | 10 |

### Hints

- Remember to create `archived_stock` before running the `WITH moved AS (DELETE ...)` CTE.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Inventory sync reference solution

```sql
CREATE TABLE stock (
    sku          text    PRIMARY KEY,
    name         text    NOT NULL,
    qty          integer NOT NULL CHECK (qty >= 0),
    unit_cents   integer NOT NULL CHECK (unit_cents > 0),
    discontinued boolean NOT NULL DEFAULT false
);

CREATE TABLE archived_stock (
    sku        text PRIMARY KEY,
    name       text NOT NULL,
    unit_cents integer NOT NULL
);

CREATE TABLE discounts (
    sku        text PRIMARY KEY,
    minus_cents integer NOT NULL
);

INSERT INTO stock (sku, name, qty, unit_cents, discontinued) VALUES
    ('S-01', 'Desk Lamp', 5, 3200, false),
    ('S-02', 'VGA Adapter', 0, 1200, true),
    ('S-03', 'Laptop Stand', 4, 4500, false);

INSERT INTO stock (sku, name, qty, unit_cents)
VALUES
    ('S-01', 'Desk Lamp', 10, 3200),
    ('S-04', 'Webcam HD', 8, 6000)
ON CONFLICT (sku) DO UPDATE
SET qty = stock.qty + EXCLUDED.qty,
    unit_cents = EXCLUDED.unit_cents;

INSERT INTO discounts VALUES ('S-03', 500);

UPDATE stock s
SET unit_cents = s.unit_cents - d.minus_cents
FROM discounts d
WHERE s.sku = d.sku;

WITH archived AS (
    DELETE FROM stock
    WHERE qty = 0 AND discontinued = true
    RETURNING sku, name, unit_cents
)
INSERT INTO archived_stock (sku, name, unit_cents)
SELECT sku, name, unit_cents FROM archived;

SELECT sku, name, qty, unit_cents FROM stock ORDER BY sku;
SELECT sku, name, unit_cents FROM archived_stock ORDER BY sku;
```

Expected output:

```text
 sku  |     name     | qty | unit_cents 
------+--------------+-----+------------
 S-01 | Desk Lamp    |  15 |       3200
 S-03 | Laptop Stand |   4 |       4000
 S-04 | Webcam HD    |   8 |       6000
(3 rows)

 sku  |    name     | unit_cents 
------+-------------+------------
 S-02 | VGA Adapter |       1200
(1 row)
```

- `'S-01'` restocks from `5` to `15`, `'S-04'` inserts, `'S-03'` drops from `4500` to `4000`, and `'S-02'` archives cleanly.
