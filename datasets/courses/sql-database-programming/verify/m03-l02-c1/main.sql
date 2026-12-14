SELECT DATE '2026-03-15' + 30                         AS plus_30_days,
       DATE '2026-12-25' - DATE '2026-03-15'           AS days_until,
       DATE '2026-01-31' + INTERVAL '1 month'          AS month_later,
       extract(year FROM DATE '2026-03-15')            AS yr,
       extract(dow  FROM DATE '2026-03-15')            AS day_of_week,
       to_char(DATE '2026-03-15', 'Dy DD Mon YYYY')    AS formatted;

SELECT age(DATE '2026-03-15', DATE '2001-07-20')       AS age_interval,
       extract(year FROM age(DATE '2026-03-15', DATE '2001-07-20')) AS age_years,
       to_date('15/03/2026', 'DD/MM/YYYY')             AS parsed;
