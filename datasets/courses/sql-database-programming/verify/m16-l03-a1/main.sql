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
