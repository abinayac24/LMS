CREATE TABLE subscriptions (
    sub_id      integer PRIMARY KEY,
    customer    text    NOT NULL,
    plan        text    NOT NULL,
    month_start date    NOT NULL,
    mrr_cents   integer NOT NULL
);

CREATE TABLE plan_tiers (
    tier_id      integer PRIMARY KEY,
    name         text NOT NULL,
    base_tier_id integer REFERENCES plan_tiers (tier_id)
);

INSERT INTO plan_tiers VALUES (1, 'Free', NULL), (2, 'Pro', 1), (3, 'Team', 2), (4, 'Enterprise', 3);

INSERT INTO subscriptions VALUES
    (1, 'Acme', 'Pro', DATE '2026-10-01', 5000),
    (2, 'Beta', 'Pro', DATE '2026-10-01', 3000),
    (3, 'Acme', 'Pro', DATE '2026-11-01', 5000),
    (4, 'Cara', 'Pro', DATE '2026-12-01', 9000),
    (5, 'Delta', 'Enterprise', DATE '2026-10-01', 20000),
    (6, 'Delta', 'Enterprise', DATE '2026-11-01', 25000),
    (7, 'Echo', 'Enterprise', DATE '2026-12-01', 30000);

-- Report 1: monthly plan MRR, MoM delta and cumulative running MRR
WITH monthly AS (
    SELECT plan, month_start, SUM(mrr_cents) AS mrr
    FROM subscriptions
    GROUP BY plan, month_start
)
SELECT plan,
       month_start,
       mrr,
       LAG(mrr) OVER (PARTITION BY plan ORDER BY month_start) AS prev_mrr,
       mrr - LAG(mrr) OVER (PARTITION BY plan ORDER BY month_start) AS mom_delta,
       SUM(mrr) OVER (PARTITION BY plan ORDER BY month_start ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS cum_mrr
FROM monthly
ORDER BY plan, month_start;

-- Report 2: top customer per plan
WITH cust_totals AS (
    SELECT plan, customer, SUM(mrr_cents) AS total_mrr
    FROM subscriptions
    GROUP BY plan, customer
),
ranked AS (
    SELECT plan, customer, total_mrr,
           ROW_NUMBER() OVER (PARTITION BY plan ORDER BY total_mrr DESC, customer) AS rn
    FROM cust_totals
)
SELECT plan, customer, total_mrr FROM ranked WHERE rn = 1 ORDER BY plan;

-- Report 3: tier upgrade path via WITH RECURSIVE
WITH RECURSIVE paths AS (
    SELECT tier_id, name, 0 AS step, name::text AS chain FROM plan_tiers WHERE base_tier_id IS NULL
    UNION ALL
    SELECT p.tier_id, p.name, c.step + 1, c.chain || ' -> ' || p.name
    FROM plan_tiers p JOIN paths c ON p.base_tier_id = c.tier_id
)
SELECT step, chain FROM paths ORDER BY step;
