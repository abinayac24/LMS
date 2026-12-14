SELECT DATE '2026-07-01' - DATE '2026-01-01'        AS days_between,
       DATE '2026-11-15' + 90                         AS plus_90,
       to_char(DATE '2026-07-04', 'FMDay')            AS day_name;
