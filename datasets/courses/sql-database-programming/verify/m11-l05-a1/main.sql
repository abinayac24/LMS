CREATE TABLE accounts (
    acct_id       integer PRIMARY KEY,
    owner         text    NOT NULL,
    balance_cents integer NOT NULL CHECK (balance_cents >= 0)
);

CREATE TABLE ledger_entries (
    entry_id     integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    acct_id      integer NOT NULL REFERENCES accounts (acct_id),
    kind         text    NOT NULL CHECK (kind IN ('debit', 'credit')),
    amount_cents integer NOT NULL CHECK (amount_cents > 0),
    note         text    NOT NULL
);

INSERT INTO accounts VALUES (1, 'Asha', 10000), (2, 'Bilal', 2500);

CREATE FUNCTION calc_fee(p_cents integer)
RETURNS integer LANGUAGE sql IMMUTABLE AS $$
    SELECT GREATEST(50, p_cents / 100);
$$;

CREATE PROCEDURE transfer_with_fee(p_from integer, p_to integer, p_cents integer)
LANGUAGE plpgsql
AS $$
DECLARE
    v_fee integer := calc_fee(p_cents);
    v_bal integer;
BEGIN
    IF p_cents <= 0 THEN RAISE EXCEPTION 'amount must be positive'; END IF;
    IF p_from = p_to THEN RAISE EXCEPTION 'cannot transfer to self'; END IF;

    SELECT balance_cents INTO STRICT v_bal FROM accounts WHERE acct_id = p_from;
    IF v_bal < p_cents + v_fee THEN
        RAISE EXCEPTION 'insufficient funds: need %, have %', p_cents + v_fee, v_bal;
    END IF;

    UPDATE accounts SET balance_cents = balance_cents - (p_cents + v_fee) WHERE acct_id = p_from;
    UPDATE accounts SET balance_cents = balance_cents + p_cents WHERE acct_id = p_to;

    INSERT INTO ledger_entries (acct_id, kind, amount_cents, note) VALUES
        (p_from, 'debit', p_cents + v_fee, 'transfer out + fee'),
        (p_to, 'credit', p_cents, 'transfer in');
END;
$$;

CREATE FUNCTION account_statement(p_acct_id integer)
RETURNS TABLE (entry_id integer, kind text, amount_cents integer, note text)
LANGUAGE sql
STABLE
AS $$
    SELECT entry_id, kind, amount_cents, note
    FROM ledger_entries
    WHERE acct_id = p_acct_id
    ORDER BY entry_id;
$$;

CALL transfer_with_fee(1, 2, 4000);

DO $$
BEGIN
    CALL transfer_with_fee(1, 2, 90000);
EXCEPTION
    WHEN OTHERS THEN
        INSERT INTO ledger_entries (acct_id, kind, amount_cents, note)
        VALUES (1, 'debit', 1, 'FAILED_TEST: ' || SQLERRM);
        DELETE FROM ledger_entries WHERE note LIKE 'FAILED_TEST:%';
END;
$$;

SELECT acct_id, owner, balance_cents FROM accounts ORDER BY acct_id;
SELECT * FROM account_statement(1);
