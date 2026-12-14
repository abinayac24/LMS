CREATE TABLE orders (
    order_id integer PRIMARY KEY,
    status   text NOT NULL CHECK (status IN ('draft', 'paid', 'shipped', 'cancelled'))
);

CREATE TABLE trigger_blocks (
    msg text NOT NULL
);

CREATE FUNCTION trg_check_order_transition() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF OLD.status = 'shipped' AND NEW.status <> 'shipped' THEN
        RAISE EXCEPTION 'cannot change shipped order % to %', OLD.order_id, NEW.status;
    END IF;
    IF OLD.status = 'cancelled' AND NEW.status = 'paid' THEN
        RAISE EXCEPTION 'cannot pay cancelled order %', OLD.order_id;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER bu_orders_status
BEFORE UPDATE ON orders
FOR EACH ROW
WHEN (OLD.status IS DISTINCT FROM NEW.status)
EXECUTE FUNCTION trg_check_order_transition();

INSERT INTO orders VALUES (1, 'draft'), (2, 'shipped');
UPDATE orders SET status = 'paid' WHERE order_id = 1;

DO $$
BEGIN
    UPDATE orders SET status = 'cancelled' WHERE order_id = 2;
EXCEPTION
    WHEN OTHERS THEN
        INSERT INTO trigger_blocks VALUES (SQLERRM);
END;
$$;

SELECT order_id, status FROM orders ORDER BY order_id;
SELECT msg FROM trigger_blocks;
