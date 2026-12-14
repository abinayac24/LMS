SET TIME ZONE 'UTC';

CREATE TABLE logins (user_name text, at timestamptz);
INSERT INTO logins VALUES
    ('asha', '2026-03-15 09:00:00+05:30'),
    ('ben',  '2026-03-15 09:00:00+00'),
    ('carl', '2026-04-02 18:45:00-04');

SELECT user_name, at FROM logins ORDER BY at;

SET TIME ZONE 'Asia/Kolkata';
SELECT user_name, at FROM logins ORDER BY at;

SET TIME ZONE 'UTC';
SELECT date_trunc('month', at) AS month, count(*) AS logins
FROM logins
GROUP BY date_trunc('month', at)
ORDER BY month;
