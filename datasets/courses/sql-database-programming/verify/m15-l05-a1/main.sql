CREATE TABLE audit_logs (
    log_id     integer PRIMARY KEY,
    tenant_id  integer NOT NULL,
    severity   text    NOT NULL CHECK (severity IN ('INFO', 'WARN', 'ERROR')),
    created_at date    NOT NULL,
    payload    jsonb   NOT NULL
);

INSERT INTO audit_logs
SELECT g,
       1 + (g % 20),
       CASE WHEN g % 40 = 0 THEN 'ERROR' WHEN g % 10 = 0 THEN 'WARN' ELSE 'INFO' END,
       DATE '2026-01-01' + (g % 180),
       CASE WHEN g % 50 = 0 THEN '{"code": 503}'::jsonb ELSE '{"code": 200}'::jsonb END
FROM generate_series(1, 5000) AS g;

CREATE INDEX idx_logs_tenant_date ON audit_logs (tenant_id, created_at);
CREATE INDEX idx_logs_errors_date ON audit_logs (created_at) WHERE severity = 'ERROR';
CREATE INDEX idx_logs_payload_gin ON audit_logs USING gin (payload);
ANALYZE audit_logs;

CREATE FUNCTION recent_tenant_errors(p_tenant integer, p_since date)
RETURNS bigint LANGUAGE sql STABLE AS $$
    SELECT COUNT(*)
    FROM audit_logs
    WHERE tenant_id = p_tenant
      AND severity = 'ERROR'
      AND created_at >= p_since;
$$;

PREPARE find_by_code (jsonb) AS
    SELECT COUNT(*) AS matched FROM audit_logs WHERE payload @> $1;

SELECT recent_tenant_errors(1, DATE '2026-05-01') AS tenant1_errors;
EXECUTE find_by_code('{"code": 503}'::jsonb);
DEALLOCATE find_by_code;

-- Verify planner uses partial/index scan (non-Seq Scan) on selective ERROR query
EXPLAIN (COSTS OFF)
SELECT log_id, tenant_id FROM audit_logs WHERE severity = 'ERROR' AND created_at >= DATE '2026-06-01';
