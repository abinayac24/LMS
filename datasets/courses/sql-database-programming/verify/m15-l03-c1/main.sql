CREATE TABLE orders (
    order_id   integer PRIMARY KEY,
    status     text NOT NULL,
    created_at date NOT NULL,
    meta       jsonb NOT NULL
);

INSERT INTO orders
SELECT g,
       CASE WHEN g % 50 = 0 THEN 'pending' ELSE 'shipped' END,
       DATE '2026-01-01' + (g % 365),
       CASE WHEN g % 25 = 0 THEN '{"express": true}'::jsonb ELSE '{}'::jsonb END
FROM generate_series(1, 3000) AS g;

CREATE INDEX idx_orders_pending ON orders (created_at) WHERE status = 'pending';
CREATE INDEX idx_orders_meta_gin ON orders USING gin (meta);
ANALYZE orders;

-- Ex4: safe dynamic PL/pgSQL helper using format('%I') + USING
CREATE FUNCTION count_by_status(p_tbl text, p_status text) RETURNS bigint LANGUAGE plpgsql AS $$
DECLARE v_cnt bigint;
BEGIN
    EXECUTE format('SELECT count(*) FROM %I WHERE status = $1', p_tbl) INTO v_cnt USING p_status;
    RETURN v_cnt;
END;
$$;

SELECT count_by_status('orders', 'pending') AS pending_orders;
SELECT COUNT(*) AS express_orders FROM orders WHERE meta @> '{"express": true}'::jsonb;
