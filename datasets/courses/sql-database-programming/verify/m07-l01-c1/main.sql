CREATE TABLE sales (
    sale_id   integer PRIMARY KEY,
    region    text    NOT NULL,
    rep       text,
    amount    integer NOT NULL,
    channel   text    NOT NULL
);

INSERT INTO sales VALUES
    (1, 'North', 'Asha', 200, 'web'),
    (2, 'North', NULL,   100, 'store'),
    (3, 'South', 'Bilal', 350, 'web'),
    (4, 'South', 'Bilal', 150, 'web');

SELECT
    COUNT(*) AS all_rows,
    COUNT(rep) AS with_rep,
    COUNT(DISTINCT rep) AS unique_reps,
    SUM(amount) AS total_amount,
    COUNT(*) FILTER (WHERE channel = 'web') AS web_sales,
    STRING_AGG(DISTINCT region, ', ' ORDER BY region) AS regions
FROM sales;
