from h import C, L, M, Q, S, links

L1 = L("INSERT, RETURNING and Upsert (ON CONFLICT)", 45, r"""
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
""", code=[
    C("Multi-row INSERT, RETURNING and ON CONFLICT upsert", r"""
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
""", output=r"""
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
""", explain=r"""
- The first `INSERT ... RETURNING` reports the generated `item_id`s (`1`, `2`).
- The second statement finds `'A100'` already exists, so it adds `EXCLUDED.qty` (`15`) to `inventory.qty` (`10 -> 25`), while inserting `'C300'` cleanly.
"""),
], links=links("insert", "dml"))

L2 = L("Safe UPDATE and DELETE Operations", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- update specific columns cleanly with `UPDATE ... SET ... WHERE ...`,
- use `UPDATE ... FROM` (PostgreSQL join update) to synchronize values from another table,
- delete rows safely with `DELETE ... WHERE` / `USING` and understand `DELETE` vs `TRUNCATE`.

## Updating and deleting safely

Never run `UPDATE` or `DELETE` without a `WHERE` clause unless you intentionally want to modify **every single row** in the table! A practical habit in interactive `psql` sessions is running `SELECT * FROM tbl WHERE ...;` first to preview the exact rows, or wrapping destructive changes in `BEGIN; ... ROLLBACK;` before `COMMIT;`.

PostgreSQL extends standard `UPDATE` and `DELETE` with `FROM` and `USING` so you can join against another table directly:

```sql
UPDATE products p
SET price_cents = p.price_cents + adj.delta
FROM price_adjustments adj
WHERE p.sku = adj.sku;
```

## Real-world application and common mistakes

Inventory adjustments, bulk status transitions (marking stale `'pending'` orders `'expired'`), and GDPR user deletions use `UPDATE`/`DELETE` with `RETURNING` to log exactly which IDs changed. Using `UPDATE ... FROM` avoids slow row-by-row loops in application code by applying all price adjustments in a single set-based join pass.

Remember: `TRUNCATE TABLE t` empties a table almost instantly by deallocating storage pages rather than scanning row-by-row, and does not fire row-level `DELETE` triggers! Note also that `TRUNCATE` acquires an `ACCESS EXCLUSIVE` table lock and requires `RESTART IDENTITY` if you also want identity sequences reset back to `1`, or `CASCADE` if foreign keys reference the truncated table. In multi-user applications, avoid `TRUNCATE` unless running controlled maintenance or test resets, because `ACCESS EXCLUSIVE` blocks concurrent `SELECT` queries until `TRUNCATE` commits! Always confirm table dependencies before running `TRUNCATE ... CASCADE` in shared environments.
""", code=[
    C("UPDATE FROM, DELETE RETURNING and conditional updates", r"""
CREATE TABLE accounts (
    acct_id integer PRIMARY KEY,
    owner   text    NOT NULL,
    tier    text    NOT NULL,
    balance integer NOT NULL
);

CREATE TABLE bonuses (
    tier  text PRIMARY KEY,
    bonus integer NOT NULL
);

INSERT INTO accounts VALUES (1, 'Asha', 'gold', 1000), (2, 'Bilal', 'silver', 400), (3, 'Cara', 'closed', 0);
INSERT INTO bonuses VALUES ('gold', 250), ('silver', 50);

UPDATE accounts a
SET balance = a.balance + b.bonus
FROM bonuses b
WHERE a.tier = b.tier
RETURNING a.acct_id, a.owner, a.balance;

DELETE FROM accounts
WHERE tier = 'closed'
RETURNING acct_id, owner;

SELECT acct_id, owner, tier, balance FROM accounts ORDER BY acct_id;
""", output=r"""
 acct_id | owner | balance 
---------+-------+---------
       1 | Asha  |    1250
       2 | Bilal |     450
(2 rows)

 acct_id | owner 
---------+-------
       3 | Cara
(1 row)

 acct_id | owner |  tier  | balance 
---------+-------+--------+---------
       1 | Asha  | gold   |    1250
       2 | Bilal | silver |     450
(2 rows)
""", explain=r"""
- `UPDATE ... FROM` joins `accounts` with `bonuses` by `tier` and returns the updated balances immediately.
- `DELETE ... RETURNING` deletes the `'closed'` account and echoes the removed row for audit logs.
"""),
], links=links("update", "delete", "dml"))

PRACTICE = L("Practice: CRUD and Upsert", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- write batch `INSERT ... SELECT` pipelines and idempotent `ON CONFLICT` sync queries,
- perform multi-table `UPDATE ... FROM` and `DELETE ... USING` operations safely,
- spot missing `WHERE` clauses and `ON CONFLICT` without unique indexes.

## Exercise 1 (beginner): INSERT from SELECT

Copy active `'vip'` customers from `raw_leads` into `customers` using `INSERT INTO ... SELECT ...`.

## Exercise 2 (intermediate): Daily metric counter upsert

Maintain `daily_hits (day date, path text, hits int, PRIMARY KEY (day, path))` and upsert hits for `'2026-12-10'` twice so counts accumulate accurately.

## Exercise 3 (intermediate): Archiving and deleting in one statement (PostgreSQL CTE)

Move cancelled orders into `archived_orders` using `WITH moved AS (DELETE FROM orders WHERE status = 'cancelled' RETURNING *) INSERT INTO archived_orders SELECT * FROM moved;`!

## Exercise 4 (debugging): Unfiltered UPDATE disaster

```sql
UPDATE employees SET salary = 50000; -- BUG: forgot WHERE emp_id = 7!
```

Always check your `WHERE` clause (or run inside `BEGIN; ...` first) before executing `UPDATE` or `DELETE`.

## Exercise 5 (advanced): Real-world scenario, price-list synchronization

Sync a staging price table into `catalog` using `ON CONFLICT (sku) DO UPDATE SET price_cents = EXCLUDED.price_cents WHERE catalog.price_cents IS DISTINCT FROM EXCLUDED.price_cents` so unchanged rows are not unnecessarily rewritten!

## Self-check challenge

Extend the `WITH moved AS (DELETE FROM live_orders ... RETURNING *)` CTE to also include a `moved_at` timestamp column when inserting into `archived_orders`, and verify `live_orders` contains only `'paid'` rows afterwards. Check also what `INSERT ... ON CONFLICT DO NOTHING RETURNING *` returns for skipped rows (nothing — only genuinely inserted rows appear!). Testing with an empty conflict batch confirms no spurious rows enter `daily_hits`.
""", code=[
    C("Solutions 2, 3 & 5: upsert counters, CTE move-delete and conditional upsert", r"""
CREATE TABLE daily_hits (
    day  date NOT NULL,
    path text NOT NULL,
    hits integer NOT NULL,
    PRIMARY KEY (day, path)
);

INSERT INTO daily_hits VALUES (DATE '2026-12-10', '/home', 120), (DATE '2026-12-10', '/docs', 45);
INSERT INTO daily_hits VALUES (DATE '2026-12-10', '/home', 30), (DATE '2026-12-10', '/pricing', 18)
ON CONFLICT (day, path) DO UPDATE SET hits = daily_hits.hits + EXCLUDED.hits;

SELECT day, path, hits FROM daily_hits ORDER BY path;

CREATE TABLE live_orders (order_id integer PRIMARY KEY, status text NOT NULL);
CREATE TABLE archived_orders (order_id integer PRIMARY KEY, status text NOT NULL);
INSERT INTO live_orders VALUES (1, 'paid'), (2, 'cancelled'), (3, 'cancelled');

WITH moved AS (
    DELETE FROM live_orders WHERE status = 'cancelled' RETURNING order_id, status
)
INSERT INTO archived_orders SELECT order_id, status FROM moved;

SELECT order_id, status FROM live_orders ORDER BY order_id;
SELECT order_id, status FROM archived_orders ORDER BY order_id;
""", output=r"""
    day     |   path   | hits 
------------+----------+------
 2026-12-10 | /docs    |   45
 2026-12-10 | /home    |  150
 2026-12-10 | /pricing |   18
(3 rows)

 order_id | status 
----------+--------
        1 | paid
(1 row)

 order_id |  status   
----------+-----------
        2 | cancelled
        3 | cancelled
(2 rows)
""", explain=r"""
- Combining `DELETE ... RETURNING` inside a `WITH` CTE atomically moves cancelled rows from `live_orders` to `archived_orders` in one statement.
"""),
])

QUIZ = L("Quiz: CRUD Operations and Upsert", 20, r"""
## Learning objectives

- test your understanding of `INSERT`, `RETURNING`, `ON CONFLICT`, `UPDATE ... FROM`, `DELETE`, and `TRUNCATE`.

Answer every question before checking the answer key below.
""", quiz=[
    Q("mcq", "What does `RETURNING id` appended to an `INSERT` statement do in PostgreSQL?", 1,
      "`RETURNING` sends back the inserted (or modified) column values directly without a separate `SELECT` round-trip.",
      options=["Rolls back the insert", "Returns the generated id from the INSERT in one round-trip", "Requires a PL/pgSQL trigger", "Is standard MySQL syntax"]),
    Q("mcq", "Inside `ON CONFLICT (sku) DO UPDATE SET ...`, what virtual table holds the incoming proposed row?", 2,
      "`EXCLUDED` holds the values from the row that failed to insert due to the conflict.",
      options=["NEW", "OLD", "EXCLUDED", "INSERTED"]),
    Q("truefalse", "`ON CONFLICT (email)` works on any text column even if there is no `UNIQUE` constraint or unique index on `email`.", False,
      "PostgreSQL needs a unique index or primary/unique constraint on the conflict target to detect conflicts."),
    Q("fill", "To empty a large table quickly by deallocating its storage pages rather than scanning rows, use `______ TABLE logs`.", "TRUNCATE",
      "`TRUNCATE` removes all rows rapidly without firing row-level `DELETE` triggers."),
    Q("debug", "What mistake does `INSERT INTO users VALUES ('Asha', 'asha@x.test');` carry in production migrations?",
      "Omitting the explicit column list `(name, email)` means adding or reordering columns later silently breaks or corrupts the insert.",
      "Always specify target columns in `INSERT INTO tbl (col1, col2) VALUES (...)`."),
    Q("mcq", "Which clause lets a PostgreSQL `UPDATE` join against values from a second table?", 0,
      "`UPDATE target SET ... FROM source WHERE target.id = source.id` is PostgreSQL's join-update syntax.",
      options=["FROM", "USING", "JOIN ON", "MERGE INTO"]),
    Q("short", "Why is `WITH d AS (DELETE FROM src WHERE ... RETURNING *) INSERT INTO dst SELECT * FROM d;` safer than separate `INSERT` and `DELETE` queries outside a transaction?",
      "Running both inside a single statement guarantees atomicity — either every moved row is inserted and deleted together, or neither happens.",
      "Separate statements without a transaction risk duplicating or losing rows on failure."),
    Q("mcq", "What happens when you run `INSERT INTO tbl (sku, qty) VALUES ('A1', 5) ON CONFLICT (sku) DO NOTHING RETURNING *;` and `'A1'` already exists?", 1,
      "Because the insert conflicted and was skipped by `DO NOTHING`, zero rows were modified and `RETURNING *` returns 0 rows.",
      options=["It returns the existing row in tbl", "It returns 0 rows", "It raises a unique_violation error", "It overwrites qty with 5"]),
])

ASSIGN = L("Assignment: Inventory Sync & Audit Pipeline", 55, r"""
## Learning objectives

- combine `INSERT ... RETURNING`, `ON CONFLICT DO UPDATE`, `UPDATE ... FROM`, and `DELETE ... RETURNING` in a single reproducible script,
- filter unchanged rows during upsert using `IS DISTINCT FROM`,
- produce clear before/after reports ordered deterministically.

## Design notes and edge cases

Build `stock` and `incoming_shipment` tables. Upsert incoming shipments so existing SKUs increment `qty` and update `unit_cents` only when changed, mark zero-quantity discontinued items for archival using `DELETE ... RETURNING` into `discontinued_stock`, and print the final active and discontinued inventory tables sorted cleanly by SKU so automated verification stays deterministic.
""", assignment={
    "title": "Inventory sync and archival",
    "brief": "Write a PostgreSQL 16 script that upserts a shipment feed into `stock`, applies promotional discounts via `UPDATE ... FROM`, and moves discontinued zero-stock rows to an archive table via a `DELETE ... RETURNING` CTE.",
    "requirements": [
        "Create `stock (sku text PRIMARY KEY, name text NOT NULL, qty integer NOT NULL CHECK (qty >= 0), unit_cents integer NOT NULL CHECK (unit_cents > 0), discontinued boolean NOT NULL DEFAULT false)`.",
        "Insert 3 initial items and apply a `shipment` batch using `INSERT ... ON CONFLICT (sku) DO UPDATE`.",
        "Apply category/SKU price adjustments from a `discounts` table using `UPDATE ... FROM`.",
        "Atomically move rows where `qty = 0 AND discontinued = true` into `archived_stock` via a `WITH ... DELETE ... RETURNING` CTE.",
        "Print both `stock` and `archived_stock` sorted by `sku`.",
    ],
    "rubric": [("Schema & constraints", 20), ("Idempotent ON CONFLICT upsert", 25),
               ("UPDATE ... FROM pricing update", 20), ("CTE DELETE RETURNING archival", 25),
               ("Sorted output & comments", 10)],
    "hints": ["Remember to create `archived_stock` before running the `WITH moved AS (DELETE ...)` CTE."],
    "solution": C("Inventory sync reference solution", r"""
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
""", output=r"""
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
""", explain=r"""
- `'S-01'` restocks from `5` to `15`, `'S-04'` inserts, `'S-03'` drops from `4500` to `4000`, and `'S-02'` archives cleanly.
"""),
})

MODULE = M("CRUD Operations: INSERT, UPDATE, DELETE and Upsert", "Inserting rows, RETURNING, ON CONFLICT upserts, UPDATE FROM, DELETE RETURNING and TRUNCATE.", [
    S("Concepts", "Inserting, updating, deleting and upserting.", [L1, L2]),
    S("Practice", "Exercises on DML and upserts.", [PRACTICE]),
    S("Assessment", "Quiz and assignment for module 5.", [QUIZ, ASSIGN]),
])
