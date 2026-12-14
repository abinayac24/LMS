from h import C, L, M, Q, S, links

L1 = L("Transactions, ACID Properties and SAVEPOINT", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- group multiple SQL statements into an atomic unit of work with `BEGIN`, `COMMIT`, and `ROLLBACK`,
- explain each letter of **ACID** (Atomicity, Consistency, Isolation, Durability),
- roll back partial steps cleanly within a transaction using `SAVEPOINT` and `ROLLBACK TO SAVEPOINT`.

## Why transactions and ACID matter

Every real-world workflow touches multiple rows or tables (debiting one account and crediting another, creating an order and decrementing stock). A **transaction** guarantees all-or-nothing execution:

- **Atomicity**: either every statement inside `BEGIN ... COMMIT` succeeds, or `ROLLBACK` undoes all of them.
- **Consistency**: transactions move the database from one valid constraint-satisfying state to another (never half-updated).
- **Isolation**: concurrent sessions do not see each other's uncommitted intermediate writes.
- **Durability**: once `COMMIT` returns, changes are flushed to PostgreSQL's Write-Ahead Log (WAL) so even a power failure cannot lose them.

Note that in PostgreSQL, **DDL statements (`CREATE TABLE`, `ALTER TABLE`, `DROP TABLE`) are also transactional**! Unlike MySQL or Oracle where DDL silently commits your current transaction, PostgreSQL lets you roll back schema migrations cleanly if a later step fails.

## Partial rollback with `SAVEPOINT`

Inside a long transaction, `SAVEPOINT sp_name;` marks a checkpoint. If a sub-step fails, `ROLLBACK TO SAVEPOINT sp_name;` discards only work since `sp_name` while keeping earlier valid changes intact inside the active transaction.

## Real-world application and common mistakes

Payment processors, booking engines, and schema migration tools rely on `BEGIN ... COMMIT` so partial crashes never corrupt multi-table invariants. A common mistake is forgetting that once *any* uncaught SQL error occurs inside an interactive `psql` transaction block, PostgreSQL enters an aborted state (`current transaction is aborted, commands ignored until end of transaction block`) until you issue `ROLLBACK` or `ROLLBACK TO SAVEPOINT`! Inside PL/pgSQL `BEGIN ... EXCEPTION` blocks, PostgreSQL automatically creates an implicit subtransaction savepoint for you.
""", code=[
    C("Atomic BEGIN/COMMIT/ROLLBACK and SAVEPOINT partial undo", r"""
CREATE TABLE seats (
    seat_no text PRIMARY KEY,
    holder  text
);

INSERT INTO seats VALUES ('1A', NULL), ('1B', NULL);

-- Failed transaction rolled back completely
BEGIN;
UPDATE seats SET holder = 'Asha' WHERE seat_no = '1A';
ROLLBACK;

-- Transaction using SAVEPOINT for partial undo
BEGIN;
UPDATE seats SET holder = 'Bilal' WHERE seat_no = '1A';
SAVEPOINT after_1a;
UPDATE seats SET holder = 'Temp' WHERE seat_no = '1B';
ROLLBACK TO SAVEPOINT after_1a;
UPDATE seats SET holder = 'Cara' WHERE seat_no = '1B';
COMMIT;

SELECT seat_no, holder FROM seats ORDER BY seat_no;
""", output=r"""
 seat_no | holder 
---------+--------
 1A      | Bilal
 1B      | Cara
(2 rows)
""", explain=r"""
- The first transaction rolls back Asha's reservation completely.
- Inside the second transaction, `ROLLBACK TO SAVEPOINT after_1a` undoes `'Temp'` on `1B` while keeping Bilal on `1A`, then assigns `'Cara'` to `1B` and commits.
"""),
], links=links("tx"))

L2 = L("Concurrency, Isolation Levels and Row Locking (MVCC)", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain how PostgreSQL **MVCC** (Multi-Version Concurrency Control) lets readers never block writers and writers never block readers,
- compare PostgreSQL's isolation levels (`READ COMMITTED`, `REPEATABLE READ`, `SERIALIZABLE`),
- prevent lost updates and race conditions using `SELECT ... FOR UPDATE`, `SKIP LOCKED`, and atomic single-statement updates.

## MVCC and isolation levels

Traditional lock-based databases force `SELECT` readers to wait behind `UPDATE` writers. PostgreSQL uses **MVCC**: updating a row writes a new row version so concurrent readers keep reading their consistent snapshot without blocking!

| Isolation level | Dirty reads? | Non-repeatable reads? | Phantom reads? | Serialization anomalies? |
|---|---|---|---|---|
| `READ COMMITTED` (PG default) | No | Possible | Possible | Possible |
| `REPEATABLE READ` | No | No | No (in PG!) | Possible (write skew) |
| `SERIALIZABLE` | No | No | No | Prevented (may raise serialization error -> retry!) |

## Preventing race conditions and deadlocks

When two sessions read `qty = 1` at the same time and both subtract `1`, a **lost update** oversells inventory! Fix it in one of two ways:
1. **Atomic conditional `UPDATE`**: `UPDATE inventory SET qty = qty - 1 WHERE sku = 'X' AND qty >= 1 RETURNING qty;` (PostgreSQL locks the matched row automatically during the update!).
2. **Explicit row lock**: `SELECT qty FROM inventory WHERE sku = 'X' FOR UPDATE;` inside `BEGIN ... COMMIT` (and `FOR UPDATE SKIP LOCKED` for concurrent job-queue workers!).

## Real-world application and common mistakes

To prevent **deadlocks** (Session A locks row 1 then waits for row 2 while Session B locks row 2 then waits for row 1), always lock multiple rows in a **consistent sorted order** (e.g., `WHERE id IN (1, 2) ORDER BY id FOR UPDATE`) and keep transactions short — never hold a DB transaction open while calling an external HTTP API!
""", code=[
    C("Atomic stock decrement and FOR UPDATE SKIP LOCKED job claim", r"""
CREATE TABLE job_queue (
    job_id integer PRIMARY KEY,
    status text NOT NULL CHECK (status IN ('queued', 'running', 'done')),
    worker text
);

INSERT INTO job_queue VALUES (1, 'queued', NULL), (2, 'queued', NULL), (3, 'done', 'w0');

-- Claim the next queued job atomically using FOR UPDATE SKIP LOCKED
BEGIN;
WITH next_job AS (
    SELECT job_id
    FROM job_queue
    WHERE status = 'queued'
    ORDER BY job_id
    FOR UPDATE SKIP LOCKED
    LIMIT 1
)
UPDATE job_queue q
SET status = 'running', worker = 'worker-1'
FROM next_job
WHERE q.job_id = next_job.job_id
RETURNING q.job_id, q.status, q.worker;
COMMIT;

SELECT job_id, status, worker FROM job_queue ORDER BY job_id;
""", output=r"""
 job_id | status  |  worker  
--------+---------+----------
      1 | running | worker-1
(1 row)

 job_id | status  |  worker  
--------+---------+----------
      1 | running | worker-1
      2 | queued  | 
      3 | done    | w0
(3 rows)
""", explain=r"""
- `FOR UPDATE SKIP LOCKED` lets multiple worker processes claim disjoint jobs concurrently without waiting on each other's row locks!
"""),
], links=links("mvcc", "tx"))

PRACTICE = L("Practice: Transactions and Concurrency", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- wrap multi-step updates in explicit `BEGIN ... COMMIT` / `SAVEPOINT` transactions,
- write race-free conditional `UPDATE ... WHERE qty >= needed` statements and `SKIP LOCKED` job claims,
- diagnose read-then-write lost-update race conditions and deadlock risks.

## Exercise 1 (beginner): Transactional DDL rollback

Demonstrate PostgreSQL's transactional DDL by starting `BEGIN`, creating a temporary test table, rolling back, and querying `to_regclass('tmp_test')` (`NULL`!).

## Exercise 2 (intermediate): Atomic inventory reservation

Decrement `stock` only when `qty >= requested` using `UPDATE ... WHERE sku = ... AND qty >= ... RETURNING qty` so concurrent callers can never drive `qty` negative even without `REPEATABLE READ`.

## Exercise 3 (intermediate): `SAVEPOINT` batch import with partial recovery

Import 3 rows in one transaction, placing a `SAVEPOINT` before a bad duplicate row so rolling back to the savepoint lets valid rows commit cleanly.

## Exercise 4 (debugging): Read-modify-write lost update

```sql
-- Session A & B both run:
SELECT balance FROM accounts WHERE id = 1; -- both read 100
-- Session A adds 50 -> writes 150; Session B adds 20 -> writes 120 (lost +50!)
```

Perform the increment atomically (`UPDATE accounts SET balance = balance + 50 WHERE id = 1;`), or lock the row with `SELECT ... FOR UPDATE` inside `BEGIN ... COMMIT`.

## Exercise 5 (advanced): Real-world scenario, ordered deadlock-free multi-row lock

Lock two wallet IDs in ascending ID order (`WHERE wallet_id IN (a, b) ORDER BY wallet_id FOR UPDATE`) before transferring between them.

## Self-check challenge

Test Exercise 1 and Exercise 3 inside `psql`, and inspect what happens when you issue `SELECT * FROM stock WHERE sku = 'SSD' FOR UPDATE NOWAIT;` from a second concurrent session while the first holds the row lock (`NOWAIT` fails immediately instead of waiting indefinitely, and `SKIP LOCKED` skips busy rows altogether for parallel queue workers!).
""", code=[
    C("Solutions 1, 2 & 3: transactional DDL, atomic reserve and SAVEPOINT recovery", r"""
-- Ex1: transactional DDL in PostgreSQL
BEGIN;
CREATE TABLE tmp_test (x integer);
ROLLBACK;
SELECT to_regclass('tmp_test') IS NULL AS ddl_rolled_back;

-- Ex2: atomic conditional stock decrement
CREATE TABLE stock (sku text PRIMARY KEY, qty integer NOT NULL CHECK (qty >= 0));
INSERT INTO stock VALUES ('SSD', 3);

UPDATE stock SET qty = qty - 2 WHERE sku = 'SSD' AND qty >= 2 RETURNING sku, qty;
UPDATE stock SET qty = qty - 5 WHERE sku = 'SSD' AND qty >= 5 RETURNING sku, qty; -- 0 rows affected

-- Ex3: SAVEPOINT recovery inside one transaction
CREATE TABLE members (id integer PRIMARY KEY, name text NOT NULL);
BEGIN;
INSERT INTO members VALUES (1, 'Asha');
SAVEPOINT before_dup;
INSERT INTO members VALUES (2, 'TempWrong');
ROLLBACK TO SAVEPOINT before_dup;
INSERT INTO members VALUES (2, 'Bilal');
COMMIT;

SELECT id, name FROM members ORDER BY id;
""", output=r"""
 ddl_rolled_back 
-----------------
 t
(1 row)

 sku | qty 
-----+-----
 SSD |   1
(1 row)

 sku | qty 
-----+-----
(0 rows)

 id | name  
----+-------
  1 | Asha
  2 | Bilal
(2 rows)
""", explain=r"""
- `to_regclass('tmp_test') IS NULL` proves `CREATE TABLE` rolled back cleanly.
- The second `UPDATE stock` matches 0 rows instead of throwing or overselling.
"""),
])

QUIZ = L("Quiz: Transactions, ACID and Concurrency", 20, r"""
## Learning objectives

- test your understanding of ACID, PostgreSQL transactional DDL, `SAVEPOINT`, MVCC, isolation levels, and row locking.

Answer every question before checking the answer key below.
""", quiz=[
    Q("mcq", "What does PostgreSQL's MVCC allow during concurrent reads and writes?", 1,
      "Readers inspect a consistent snapshot of committed row versions while writers create new versions, so readers do not block writers and writers do not block readers.",
      options=["Only one SELECT can run at a time", "Readers never block writers and writers never block readers", "Uncommitted writes are visible to everyone", "Tables are locked exclusively on every SELECT"]),
    Q("truefalse", "In PostgreSQL, `CREATE TABLE` and `ALTER TABLE` inside `BEGIN ... ROLLBACK;` are rolled back cleanly.", True,
      "PostgreSQL supports transactional DDL for almost all schema commands (unlike MySQL/Oracle)."),
    Q("mcq", "What is PostgreSQL's default transaction isolation level?", 0,
      "`READ COMMITTED` is PostgreSQL's default; each statement sees data committed before that statement began.",
      options=["READ COMMITTED", "READ UNCOMMITTED", "REPEATABLE READ", "SERIALIZABLE"]),
    Q("fill", "Which `SELECT` locking clause allows worker processes to grab available queue rows without blocking on rows locked by other workers?", "SKIP LOCKED",
      "`FOR UPDATE SKIP LOCKED` skips rows currently locked by another transaction."),
    Q("debug", "Why should your application NEVER keep a PostgreSQL transaction open while making an external HTTP payment API call?",
      "Holding a transaction open pins row locks and MVCC snapshots for seconds, blocking other writers and delaying autovacuum cleanup.",
      "Do external I/O outside database transactions; record an idempotent `'pending'` row first, call the API, then commit the status update."),
    Q("mcq", "How do you guarantee two concurrent transfers `(1 -> 2)` and `(2 -> 1)` never deadlock on row locks?", 2,
      "Locking rows in a consistent canonical order (e.g., smaller ID first via `ORDER BY acct_id FOR UPDATE`) eliminates circular lock waits.",
      options=["Use READ UNCOMMITTED", "Disable foreign keys", "Always acquire row locks in a consistent sorted ID order", "Use SAVEPOINT after every update"]),
    Q("short", "When using `SERIALIZABLE` isolation in PostgreSQL, what must application code be prepared to do if two concurrent transactions conflict?",
      "Catch serialization failure error (`SQLSTATE 40001`) and retry the entire transaction from the beginning.",
      "`SERIALIZABLE` aborts one conflicting transaction rather than permitting write skew."),
])

ASSIGN = L("Assignment: Transactional Ticket Booking & Lock-Safe Workflow", 60, r"""
## Learning objectives

- combine `BEGIN`/`COMMIT`, `SAVEPOINT`, `SELECT ... FOR UPDATE`, and `SERIALIZABLE` / atomic conditional updates in PostgreSQL 16,
- prevent double-booking and overselling cleanly under constraints,
- record an atomic multi-step booking with partial rollback on optional add-ons.

## Design notes and edge cases

Build `events (event_id, title, seats_left >= 0)`, `bookings (booking_id, event_id, customer, qty, status)`, and `addons (booking_id, item, price_cents)`. Implement an atomic booking transaction that locks the event row with `FOR UPDATE`, verifies `seats_left >= qty`, decrements `seats_left`, creates the booking, attempts an optional add-on protected by a `SAVEPOINT`, rolls back only the failed add-on, and commits the confirmed seat booking cleanly.
""", assignment={
    "title": "Lock-safe ticket booking transaction",
    "brief": "Write a PostgreSQL 16 transactional script using `FOR UPDATE`, `SAVEPOINT`, atomic seat checks, and deterministic verification queries.",
    "requirements": [
        "Create `events`, `bookings`, and `addons` tables with `CHECK (seats_left >= 0)` and foreign keys.",
        "Book 2 seats for `'Asha'` inside `BEGIN ... COMMIT` using `SELECT ... FOR UPDATE` / conditional update, inserting into `bookings`.",
        "Use a `SAVEPOINT before_addon` inside the same transaction to try an invalid add-on or undo a cancelled add-on via `ROLLBACK TO SAVEPOINT before_addon`, then commit the valid booking.",
        "Attempt an oversell (`qty = 100` when fewer seats remain) inside a separate transaction/block that leaves `seats_left` untouched.",
        "Print final `events`, `bookings`, and `addons` tables sorted by primary key.",
    ],
    "rubric": [("Schema & non-negative seat constraint", 20), ("Row-locked atomic booking transaction", 30),
               ("SAVEPOINT partial undo & commit", 25), ("Oversell rejection leaving state consistent", 15),
               ("Clean formatting & deterministic ORDER BY", 10)],
    "hints": ["Remember to avoid `SELECT ... FOR UPDATE` outside a `BEGIN ... COMMIT` block (in autocommit mode locks release immediately after the single statement)."],
    "solution": C("Ticket booking transaction reference solution", r"""
CREATE TABLE events (
    event_id   integer PRIMARY KEY,
    title      text    NOT NULL,
    seats_left integer NOT NULL CHECK (seats_left >= 0)
);

CREATE TABLE bookings (
    booking_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    event_id   integer NOT NULL REFERENCES events (event_id),
    customer   text    NOT NULL,
    seats      integer NOT NULL CHECK (seats > 0),
    status     text    NOT NULL CHECK (status IN ('confirmed', 'cancelled'))
);

CREATE TABLE addons (
    addon_id    integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    booking_id  integer NOT NULL REFERENCES bookings (booking_id),
    item        text    NOT NULL,
    price_cents integer NOT NULL CHECK (price_cents > 0)
);

INSERT INTO events VALUES (1, 'PostgreSQL Conf', 5);

BEGIN;
DO $$
DECLARE
    v_seats integer;
    v_bid   integer;
BEGIN
    SELECT seats_left INTO v_seats FROM events WHERE event_id = 1 FOR UPDATE;
    IF v_seats < 2 THEN RAISE EXCEPTION 'sold out'; END IF;
    UPDATE events SET seats_left = seats_left - 2 WHERE event_id = 1;
    INSERT INTO bookings (event_id, customer, seats, status)
    VALUES (1, 'Asha', 2, 'confirmed') RETURNING booking_id INTO v_bid;
    INSERT INTO addons (booking_id, item, price_cents) VALUES (v_bid, 'Workshop Pass', 5000);
END;
$$;
SAVEPOINT before_extra_addon;
INSERT INTO addons (booking_id, item, price_cents) VALUES (1, 'VIP Parking', 2000);
ROLLBACK TO SAVEPOINT before_extra_addon;
COMMIT;

-- Attempt oversell of 10 seats cleanly rolled back
DO $$
BEGIN
    UPDATE events SET seats_left = seats_left - 10 WHERE event_id = 1;
EXCEPTION WHEN check_violation THEN
    INSERT INTO bookings (event_id, customer, seats, status) VALUES (1, 'Oversell-Cancelled', 10, 'cancelled');
END;
$$;

SELECT event_id, title, seats_left FROM events;
SELECT booking_id, event_id, customer, seats, status FROM bookings ORDER BY booking_id;
SELECT addon_id, booking_id, item, price_cents FROM addons ORDER BY addon_id;
""", output=r"""
 event_id |      title      | seats_left 
----------+-----------------+------------
        1 | PostgreSQL Conf |          3
(1 row)

 booking_id | event_id |      customer      | seats |  status   
------------+----------+--------------------+-------+-----------
          1 |        1 | Asha               |     2 | confirmed
          2 |        1 | Oversell-Cancelled |    10 | cancelled
(2 rows)

 addon_id | booking_id |     item      | price_cents 
----------+------------+---------------+-------------
        1 |          1 | Workshop Pass |        5000
(1 row)
""", explain=r"""
- `FOR UPDATE` locks event `1` while decrementing `5 -> 3` seats; `ROLLBACK TO SAVEPOINT before_extra_addon` removes `'VIP Parking'` while preserving `'Workshop Pass'` and Asha's booking.
- The `10`-seat oversell hits `CHECK (seats_left >= 0)` (`check_violation`), keeping `seats_left = 3`.
"""),
})

MODULE = M("Transactions, ACID, Concurrency and Locking", "BEGIN/COMMIT/ROLLBACK, ACID, SAVEPOINT, MVCC, isolation levels, FOR UPDATE and SKIP LOCKED.", [
    S("Concepts", "ACID, MVCC, isolation and locking.", [L1, L2]),
    S("Practice", "Exercises on transactions and concurrency.", [PRACTICE]),
    S("Assessment", "Quiz and assignment for module 13.", [QUIZ, ASSIGN]),
])
