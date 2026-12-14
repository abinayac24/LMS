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

## Assignment: Capstone: Library Management & Lending Database

Build a complete PostgreSQL 16 Library Management & Lending Database combining 3NF schema, partial unique index, row-locked borrow/return procedures, audit triggers, views, and window-function reports.

### Requirements

1. Create normalized tables `authors`, `books`, `members`, `loans`, and `loan_audit` with appropriate `PRIMARY KEY`, `FOREIGN KEY`, `UNIQUE`, and `CHECK` constraints.
2. Add a partial unique index `uq_active_member_book ON loans (member_id, book_id) WHERE returned_on IS NULL`.
3. Implement `PROCEDURE borrow_book(p_member_id, p_book_id, p_loan_date)` (locking `books` `FOR UPDATE`, verifying `available_copies > 0`, decrementing copies, inserting loan) and `PROCEDURE return_book(p_loan_id, p_return_date)`.
4. Attach an `AFTER INSERT OR UPDATE` trigger on `loans` writing to `loan_audit`, and a `BEFORE UPDATE OR DELETE` append-only trigger on `loan_audit`.
5. Create `v_catalog_status` view, test borrowing/returning and catching a zero-stock borrow attempt cleanly via `DO $$ ... EXCEPTION`, and run a `DENSE_RANK()` most-borrowed books report.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| 3NF schema, constraints & partial unique index | 25 |
| Row-locked borrow_book & return_book procedures | 25 |
| Audit triggers & append-only guard | 20 |
| Views & window-function lending report | 20 |
| Edge-case testing & deterministic output | 10 |

### Hints

- In `return_book`, verify `returned_on IS NULL` before updating `returned_on` and incrementing `available_copies` so returning twice cannot inflate stock!

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Capstone library database reference solution

```sql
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
```

Expected output:

```text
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
```

- Borrowing book `2` leaves `0` copies, rejecting Bilal's borrow attempt cleanly; returning loan `1` restores `available_copies` to `1` and writes a `'RETURN'` row to `loan_audit`.
