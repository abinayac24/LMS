CREATE TABLE daily_sales (
    region text NOT NULL,
    day    date NOT NULL,
    rev    integer NOT NULL,
    PRIMARY KEY (region, day)
);

INSERT INTO daily_sales VALUES
    ('North', DATE '2026-12-01', 100),
    ('North', DATE '2026-12-02', 150),
    ('North', DATE '2026-12-03', 120),
    ('South', DATE '2026-12-01', 200),
    ('South', DATE '2026-12-02', 200);

WITH enriched AS (
    SELECT region, day, rev,
           SUM(rev) OVER (PARTITION BY region ORDER BY day ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_rev,
           rev - LAG(rev) OVER (PARTITION BY region ORDER BY day) AS delta_prev,
           ROW_NUMBER() OVER (PARTITION BY region ORDER BY rev DESC, day ASC) AS rn
    FROM daily_sales
)
SELECT region, day, rev, running_rev, delta_prev, rn
FROM enriched
ORDER BY region, day;
