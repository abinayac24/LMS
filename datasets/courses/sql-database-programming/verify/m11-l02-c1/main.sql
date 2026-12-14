CREATE TABLE wallets (
    wallet_id integer PRIMARY KEY,
    owner     text    NOT NULL,
    balance   integer NOT NULL CHECK (balance >= 0)
);

INSERT INTO wallets VALUES (1, 'Asha', 1000), (2, 'Bilal', 300);

CREATE PROCEDURE transfer_funds(p_from integer, p_to integer, p_amount integer)
LANGUAGE plpgsql
AS $$
DECLARE
    v_bal integer;
BEGIN
    IF p_amount <= 0 THEN
        RAISE EXCEPTION 'transfer amount must be positive';
    END IF;
    IF p_from = p_to THEN
        RAISE EXCEPTION 'source and destination wallets must differ';
    END IF;

    SELECT balance INTO STRICT v_bal FROM wallets WHERE wallet_id = p_from;
    IF v_bal < p_amount THEN
        RAISE EXCEPTION 'insufficient funds in wallet % (has %, needs %)', p_from, v_bal, p_amount;
    END IF;

    UPDATE wallets SET balance = balance - p_amount WHERE wallet_id = p_from;
    UPDATE wallets SET balance = balance + p_amount WHERE wallet_id = p_to;
END;
$$;

CALL transfer_funds(1, 2, 250);

-- Demonstrate catching procedure failure cleanly in an anonymous DO block
DO $$
BEGIN
    CALL transfer_funds(1, 2, 9999);
EXCEPTION
    WHEN OTHERS THEN
        INSERT INTO wallets VALUES (99, 'AUDIT:' || SQLERRM, 0);
END;
$$;

SELECT wallet_id, owner, balance FROM wallets ORDER BY wallet_id;
