from h import C, L, M, Q, S, links

L_REVISION = L("Course Revision and SQL Technical Interview Preparation", 60, r"""
## Learning objectives

By the end of this lesson you will be able to:

- synthesize core SQL concepts across relational design, querying, window analytics, PL/pgSQL, transactions, and indexing,
- answer high-frequency SQL technical interview questions clearly with PostgreSQL examples,
- apply a pre-production query and schema review checklist before shipping migrations.

## Big-picture SQL & PostgreSQL mental model

1. **Data integrity first**: enforce non-nulls, domain ranges (`CHECK`), uniqueness (including partial unique indexes for soft deletes), and referential policies (`RESTRICT`/`CASCADE`) inside the schema so bad data cannot enter from any service.
2. **Think in sets, not loops**: express filtering, joins, grouping (`FILTER (WHERE ...)`), CTEs, and window rankings (`ROW_NUMBER`, `LAG`) declaratively in SQL rather than pulling thousands of rows into application loops.
3. **Respect three-valued logic (`NULL`)**: use `IS NULL`, `IS DISTINCT FROM`, `COALESCE`, and `NOT EXISTS` (never `NOT IN` on nullable subqueries!).
4. **Design for concurrency and speed**: keep transactions short, use atomic conditional `UPDATE` or `FOR UPDATE SKIP LOCKED`, index leading equality/foreign-key columns, and inspect `EXPLAIN (ANALYZE, BUFFERS)` on real data volumes.

## High-frequency interview topics

- **`WHERE` vs `HAVING`**: `WHERE` filters rows before grouping; `HAVING` filters groups after aggregation.
- **`LEFT JOIN` filter placement**: filtering the right table in `WHERE` turns `LEFT JOIN` into `INNER JOIN`; put optional conditions in `ON`.
- **`ROW_NUMBER` vs `RANK` vs `DENSE_RANK`**: `1,2,3` vs `1,1,3` vs `1,1,2` on ties.
- **Sargability**: avoid wrapping indexed columns in functions like `lower(col)` or `EXTRACT(YEAR FROM d)` unless matching an expression index exists.
- **Triggers vs Procedures**: put table-local normalization/audit logs in triggers, and multi-table transactional workflows (such as transfers or checkout) in stored procedures.
""", code=[
    C("Interview synthesis: CTE + window top-1 + EXISTS + FILTER", r"""
CREATE TABLE dept (id integer PRIMARY KEY, name text NOT NULL);
CREATE TABLE emp (id integer PRIMARY KEY, name text NOT NULL, dept_id integer REFERENCES dept (id), salary integer NOT NULL);

INSERT INTO dept VALUES (1, 'Eng'), (2, 'Sales'), (3, 'Legal');
INSERT INTO emp VALUES (10, 'Asha', 1, 180), (11, 'Bilal', 1, 150), (12, 'Cara', 2, 160);

-- Highest earner per department (including empty Legal via LEFT JOIN)
WITH ranked AS (
    SELECT e.dept_id, e.name, e.salary,
           ROW_NUMBER() OVER (PARTITION BY e.dept_id ORDER BY e.salary DESC, e.id) AS rn
    FROM emp e
)
SELECT d.name AS dept, COALESCE(r.name, '(vacant)') AS top_earner, r.salary
FROM dept d
LEFT JOIN ranked r ON r.dept_id = d.id AND r.rn = 1
ORDER BY d.id;
""", output=r"""
 dept  | top_earner | salary 
-------+------------+--------
 Eng   | Asha       |    180
 Sales | Cara       |    160
 Legal | (vacant)   |       
(3 rows)
""", explain=r"""
- Combining `ROW_NUMBER()` in a CTE with `LEFT JOIN ranked r ON ... AND r.rn = 1` keeps empty department `'Legal'` cleanly in the result!
"""),
], links=links("select", "window", "explain"))

L_DRILLS = L("Practice: SQL Code Review and Query Debugging Drills", 45, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- audit SQL queries and migrations for `NULL`, `LEFT JOIN`, fan-out, and index-disabling bugs,
- refactor slow or unsafe SQL into clean, sargable, injection-safe PostgreSQL queries.

## Five-point SQL review checklist

1. **`NOT IN` with NULLs**: replace `WHERE id NOT IN (SELECT mgr_id FROM ...)` with `NOT EXISTS`.
2. **`LEFT JOIN` + `WHERE`**: move right-table predicates into `ON` so unmatched left rows survive.
3. **Parameter shadowing in PL/pgSQL**: prefix arguments (`p_email`) instead of matching column names.
4. **Non-sargable date filters**: rewrite `EXTRACT(YEAR FROM ts) = 2026` as `ts >= '2026-01-01' AND ts < '2027-01-01'`.
5. **Unordered pagination**: always end `ORDER BY` with a unique primary key before `LIMIT/OFFSET` or keyset comparison.

## Self-check refactoring drill

Inspect the fixed query below: instead of joining two independent child tables (`orders` and `tickets`) directly onto `customers` (which multiplies sums!), aggregate each child table inside its own CTE first, then `LEFT JOIN` both summaries onto `customers`. That pattern prevents Cartesian inflation regardless of how many rows either child holds.

## Self-check verification drill

Before starting the capstone, review these three questions: (1) Why does `COUNT(o.order_id)` return `0` for `Bilal` while `COUNT(*)` would return `1` on a `LEFT JOIN`? (2) Why does wrapping `WHERE` conditions with `COALESCE` around nullable columns block standard B-tree index seeks? (3) Why must every paginated `ORDER BY` end with a unique key tie-breaker? Confirm your answers against the refactored query below and verify that `Bilal` appears with `0` orders, `0` spend, and `0` support tickets cleanly.
""", code=[
    C("Fan-out-safe multi-child customer summary with CTEs", r"""
CREATE TABLE customers (cid integer PRIMARY KEY, name text NOT NULL);
CREATE TABLE orders (oid integer PRIMARY KEY, cid integer REFERENCES customers (cid), cents integer NOT NULL);
CREATE TABLE tickets (tid integer PRIMARY KEY, cid integer REFERENCES customers (cid));

INSERT INTO customers VALUES (1, 'Asha'), (2, 'Bilal');
INSERT INTO orders VALUES (10, 1, 500), (11, 1, 700);
INSERT INTO tickets VALUES (100, 1), (101, 1), (102, 1);

WITH ord_agg AS (
    SELECT cid, COUNT(*) AS order_cnt, SUM(cents) AS spend_cents FROM orders GROUP BY cid
),
tkt_agg AS (
    SELECT cid, COUNT(*) AS ticket_cnt FROM tickets GROUP BY cid
)
SELECT c.cid, c.name,
       COALESCE(o.order_cnt, 0) AS orders,
       COALESCE(o.spend_cents, 0) AS spend_cents,
       COALESCE(t.ticket_cnt, 0) AS tickets
FROM customers c
LEFT JOIN ord_agg o ON o.cid = c.cid
LEFT JOIN tkt_agg t ON t.cid = c.cid
ORDER BY c.cid;
""", output=r"""
 cid | name  | orders | spend_cents | tickets 
-----+-------+--------+-------------+---------
   1 | Asha  |      2 |        1200 |       3
   2 | Bilal |      0 |           0 |       0
(2 rows)
""", explain=r"""
- Asha has `2` orders (`1200` cents) and `3` tickets; pre-aggregating prevents multiplying `1200 x 3 = 3600`!
"""),
])

L_CAPSTONE = L("Capstone Project: Library Management & Lending Database", 120, r"""
## Learning objectives

By the end of this capstone project you will be able to:

- architect a complete, normalized PostgreSQL 16 database combining constraints, indexes, triggers, procedures, views, CTEs, and window functions,
- enforce real lending invariants (prevent borrowing when `available_copies = 0`, track immutable loan audit logs, block double active loans of the same book by the same member),
- deliver deterministic analytical reports over borrowing trends and overdue loans.

## Capstone overview

You will build a **Library Management & Lending Database** from scratch in `main.sql`:
- **3NF Schema**: `authors`, `books` (`isbn UNIQUE`, `total_copies >= 1`, `available_copies` between `0` and `total_copies`), `members`, `loans` (partial unique index forbidding the same member from having two unreturned loans of the same book simultaneously!), and `loan_audit` (append-only via trigger!).
- **Stored Procedures & Triggers**: `borrow_book(p_member_id, p_book_id)` and `return_book(p_loan_id)` using `FOR UPDATE` row locking and decrementing/incrementing `available_copies`, plus an `AFTER INSERT OR UPDATE` audit trigger on `loans` and an append-only guard on `loan_audit`.
- **Views & Analytical Reports**: `v_book_availability` live view plus a CTE + window report ranking top borrowed books (`DENSE_RANK`) and overdue members.
""", assignment={
    "title": "Capstone: Library Management & Lending Database",
    "brief": "Build a complete PostgreSQL 16 Library Management & Lending Database combining 3NF schema, partial unique index, row-locked borrow/return procedures, audit triggers, views, and window-function reports.",
    "requirements": [
        "Create normalized tables `authors`, `books`, `members`, `loans`, and `loan_audit` with appropriate `PRIMARY KEY`, `FOREIGN KEY`, `UNIQUE`, and `CHECK` constraints.",
        "Add a partial unique index `uq_active_member_book ON loans (member_id, book_id) WHERE returned_on IS NULL`.",
        "Implement `PROCEDURE borrow_book(p_member_id, p_book_id, p_loan_date)` (locking `books` `FOR UPDATE`, verifying `available_copies > 0`, decrementing copies, inserting loan) and `PROCEDURE return_book(p_loan_id, p_return_date)`.",
        "Attach an `AFTER INSERT OR UPDATE` trigger on `loans` writing to `loan_audit`, and a `BEFORE UPDATE OR DELETE` append-only trigger on `loan_audit`.",
        "Create `v_catalog_status` view, test borrowing/returning and catching a zero-stock borrow attempt cleanly via `DO $$ ... EXCEPTION`, and run a `DENSE_RANK()` most-borrowed books report.",
    ],
    "rubric": [("3NF schema, constraints & partial unique index", 25), ("Row-locked borrow_book & return_book procedures", 25),
               ("Audit triggers & append-only guard", 20), ("Views & window-function lending report", 20),
               ("Edge-case testing & deterministic output", 10)],
    "hints": ["In `return_book`, verify `returned_on IS NULL` before updating `returned_on` and incrementing `available_copies` so returning twice cannot inflate stock!"],
    "solution": C("Capstone library database reference solution", r"""
CREATE TABLE authors (
    author_id integer PRIMARY KEY,
    name      text NOT NULL UNIQUE
);

CREATE TABLE books (
    book_id          integer PRIMARY KEY,
    isbn             text    NOT NULL UNIQUE,
    title            text    NOT NULL,
    author_id        integer NOT NULL REFERENCES authors (author_id),
    total_copies     integer NOT NULL CHECK (total_copies > 0),
    available_copies integer NOT NULL CHECK (available_copies >= 0 AND available_copies <= total_copies)
);

CREATE TABLE members (
    member_id integer PRIMARY KEY,
    name      text NOT NULL,
    email     text NOT NULL UNIQUE
);

CREATE TABLE loans (
    loan_id     integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    book_id     integer NOT NULL REFERENCES books (book_id),
    member_id   integer NOT NULL REFERENCES members (member_id),
    loaned_on   date    NOT NULL,
    due_on      date    NOT NULL,
    returned_on date,
    CONSTRAINT chk_loan_dates CHECK (due_on >= loaned_on AND (returned_on IS NULL OR returned_on >= loaned_on))
);

CREATE UNIQUE INDEX uq_active_member_book ON loans (member_id, book_id) WHERE returned_on IS NULL;
CREATE INDEX idx_loans_book ON loans (book_id);

CREATE TABLE loan_audit (
    audit_id  integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    loan_id   integer NOT NULL,
    action    text    NOT NULL,
    book_id   integer NOT NULL,
    member_id integer NOT NULL
);

CREATE TABLE errors_caught (msg text NOT NULL);

CREATE FUNCTION trg_audit_loans() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        INSERT INTO loan_audit (loan_id, action, book_id, member_id) VALUES (NEW.loan_id, 'BORROW', NEW.book_id, NEW.member_id);
    ELSIF TG_OP = 'UPDATE' AND OLD.returned_on IS NULL AND NEW.returned_on IS NOT NULL THEN
        INSERT INTO loan_audit (loan_id, action, book_id, member_id) VALUES (NEW.loan_id, 'RETURN', NEW.book_id, NEW.member_id);
    END IF;
    RETURN NULL;
END;
$$;

CREATE FUNCTION trg_immutable_audit() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'loan_audit is immutable';
END;
$$;

CREATE TRIGGER ai_u_loans AFTER INSERT OR UPDATE ON loans FOR EACH ROW EXECUTE FUNCTION trg_audit_loans();
CREATE TRIGGER bud_loan_audit BEFORE UPDATE OR DELETE ON loan_audit FOR EACH ROW EXECUTE FUNCTION trg_immutable_audit();

CREATE PROCEDURE borrow_book(p_member_id integer, p_book_id integer, p_date date)
LANGUAGE plpgsql AS $$
DECLARE v_avail integer;
BEGIN
    SELECT available_copies INTO STRICT v_avail FROM books WHERE book_id = p_book_id FOR UPDATE;
    IF v_avail <= 0 THEN
        RAISE EXCEPTION 'no copies available for book %', p_book_id;
    END IF;
    UPDATE books SET available_copies = available_copies - 1 WHERE book_id = p_book_id;
    INSERT INTO loans (book_id, member_id, loaned_on, due_on)
    VALUES (p_book_id, p_member_id, p_date, p_date + 14);
END;
$$;

CREATE PROCEDURE return_book(p_loan_id integer, p_date date)
LANGUAGE plpgsql AS $$
DECLARE
    v_book_id integer;
    v_ret     date;
BEGIN
    SELECT book_id, returned_on INTO STRICT v_book_id, v_ret FROM loans WHERE loan_id = p_loan_id FOR UPDATE;
    IF v_ret IS NOT NULL THEN
        RAISE EXCEPTION 'loan % already returned', p_loan_id;
    END IF;
    UPDATE loans SET returned_on = p_date WHERE loan_id = p_loan_id;
    UPDATE books SET available_copies = available_copies + 1 WHERE book_id = v_book_id;
END;
$$;

CREATE VIEW v_catalog_status AS
SELECT b.book_id, b.title, a.name AS author, b.available_copies, b.total_copies
FROM books b JOIN authors a ON a.author_id = b.author_id;

INSERT INTO authors VALUES (1, 'Martin Kleppmann'), (2, 'Alex Petrov');
INSERT INTO books VALUES
    (1, '978-1449373320', 'Designing Data-Intensive Applications', 1, 2, 2),
    (2, '978-1492040347', 'Database Internals', 2, 1, 1);
INSERT INTO members VALUES (1, 'Asha', 'asha@lib.test'), (2, 'Bilal', 'bilal@lib.test');

CALL borrow_book(1, 2, DATE '2026-12-01');
CALL borrow_book(1, 1, DATE '2026-12-02');
CALL borrow_book(2, 1, DATE '2026-12-03');

-- Book 2 has 0 copies left: borrowing by Bilal fails cleanly
DO $$
BEGIN
    CALL borrow_book(2, 2, DATE '2026-12-04');
EXCEPTION WHEN OTHERS THEN
    INSERT INTO errors_caught VALUES (SQLERRM);
END;
$$;

CALL return_book(1, DATE '2026-12-10');

-- Reports
SELECT book_id, title, author, available_copies, total_copies FROM v_catalog_status ORDER BY book_id;

WITH counts AS (
    SELECT b.book_id, b.title, COUNT(l.loan_id) AS times_borrowed
    FROM books b LEFT JOIN loans l ON l.book_id = b.book_id
    GROUP BY b.book_id, b.title
)
SELECT book_id, title, times_borrowed,
       DENSE_RANK() OVER (ORDER BY times_borrowed DESC) AS popularity_rank
FROM counts
ORDER BY popularity_rank, book_id;

SELECT audit_id, loan_id, action, book_id, member_id FROM loan_audit ORDER BY audit_id;
SELECT msg FROM errors_caught;
""", output=r"""
 book_id |                 title                 |      author      | available_copies | total_copies 
---------+---------------------------------------+------------------+------------------+--------------
       1 | Designing Data-Intensive Applications | Martin Kleppmann |                0 |            2
       2 | Database Internals                    | Alex Petrov      |                1 |            1
(2 rows)

 book_id |                 title                 | times_borrowed | popularity_rank 
---------+---------------------------------------+----------------+-----------------
       1 | Designing Data-Intensive Applications |              2 |               1
       2 | Database Internals                    |              1 |               2
(2 rows)

 audit_id | loan_id | action | book_id | member_id 
----------+---------+--------+---------+-----------
        1 |       1 | BORROW |       2 |         1
        2 |       2 | BORROW |       1 |         1
        3 |       3 | BORROW |       1 |         2
        4 |       1 | RETURN |       2 |         1
(4 rows)

              msg               
--------------------------------
 no copies available for book 2
(1 row)
""", explain=r"""
- Borrowing book `2` leaves `0` copies, rejecting Bilal's borrow attempt cleanly; returning loan `1` restores `available_copies` to `1` and writes a `'RETURN'` row to `loan_audit`.
"""),
})

L_FINAL = L("Final Assessment: Comprehensive PostgreSQL and SQL Mastery", 45, r"""
## Learning objectives

- verify comprehensive mastery across SQL querying, constraints, joins, CTEs, window functions, PL/pgSQL, triggers, transactions, normalization, indexing, and security.

Attempt every question before checking the answer key below.
""", quiz=[
    Q("mcq", "Which expression correctly checks whether nullable `status` differs from `'closed'` (including when `status` is `NULL`)?", 2,
      "`IS DISTINCT FROM` treats `NULL` as comparable and evaluates `NULL IS DISTINCT FROM 'closed'` to `TRUE`.",
      options=["status <> 'closed'", "status != 'closed'", "status IS DISTINCT FROM 'closed'", "status NOT IN ('closed')"]),
    Q("output", "What does `SELECT COUNT(*), COUNT(x), SUM(x) FROM t;` return when `t` has rows `(10), (NULL), (20)`?", "3, 2, 30",
      "`COUNT(*)` counts all 3 rows; `COUNT(x)` and `SUM(x)` ignore `NULL`.",
      code="-- t(x) has 10, NULL, 20"),
    Q("mcq", "Where should a filter on a `LEFT JOIN`'s right-hand table (`AND o.status = 'paid'`) go so unmatched left rows are preserved?", 1,
      "Placing right-table filters in `ON` preserves unmatched left rows with `NULL`s; placing them in `WHERE` turns the join into an `INNER JOIN`.",
      options=["In WHERE", "In the JOIN ... ON clause", "In HAVING", "In ORDER BY"]),
    Q("truefalse", "In PostgreSQL, `DROP TABLE` and `CREATE TABLE` executed inside `BEGIN ... ROLLBACK;` are rolled back completely.", True,
      "PostgreSQL supports transactional DDL."),
    Q("fill", "Which window function assigns consecutive ranks `1, 1, 2` with no gaps when two rows tie for first place?", "DENSE_RANK",
      "`DENSE_RANK()` leaves no gaps on ties, unlike `RANK()` (`1, 1, 3`)."),
    Q("debug", "Why does `SELECT * FROM users WHERE lower(email) = 'a@b.test'` skip a normal index on `users(email)`?",
      "Calling `lower(email)` transforms the indexed column; create an expression index `ON users (lower(email))` to accelerate case-insensitive lookups.",
      "Keep indexed columns unwrapped in `WHERE` or match them with an expression index."),
    Q("mcq", "Which clause prevents two concurrent workers from locking or claiming the same queued row?", 0,
      "`FOR UPDATE SKIP LOCKED` skips rows locked by other active transactions.",
      options=["FOR UPDATE SKIP LOCKED", "WITH HOLD", "ON CONFLICT DO NOTHING", "READ UNCOMMITTED"]),
    Q("truefalse", "Using `NOT IN (SELECT dept_id FROM ...)` is safe even if `dept_id` contains `NULL`s.", False,
      "A single `NULL` in `NOT IN` makes the entire predicate evaluate to `UNKNOWN`, returning 0 rows; use `NOT EXISTS` instead."),
    Q("short", "Explain how a partial unique index fixes the soft-delete uniqueness problem (`deleted_at timestamptz`).",
      "`CREATE UNIQUE INDEX ... ON tbl (email) WHERE deleted_at IS NULL` enforces uniqueness only among active rows, allowing a deleted email to be registered again later.",
      "Soft-deleted rows stay in the table for history without blocking active uniqueness."),
    Q("short", "What is the primary defence against SQL injection in both application code and dynamic PL/pgSQL?",
      "Always separate SQL syntax from data using parameterized queries (`$1, $2`), and use `format('... %I ...', ident) USING val` in dynamic PL/pgSQL.",
      "Never concatenate user input directly into SQL strings."),
])

MODULE = M("Capstone Project, Revision and Final Assessment", "Course revision, interview prep, query debugging drills, Library Management capstone and final assessment.", [
    S("Revision", "Course synthesis and SQL review drills.", [L_REVISION, L_DRILLS]),
    S("Assessment", "Capstone project and final assessment.", [L_CAPSTONE, L_FINAL]),
])
