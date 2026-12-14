CREATE TABLE expenses (
    id       integer PRIMARY KEY,
    dept     text NOT NULL,
    category text NOT NULL,
    cents    integer NOT NULL
);

INSERT INTO expenses VALUES
    (1, 'Eng', 'Cloud', 12000),
    (2, 'Eng', 'Cloud', 8000),
    (3, 'Eng', 'Tools', 3000),
    (4, 'Sales', 'Travel', 9500),
    (5, 'Sales', 'Tools', 1500);

-- Departments with total spend >= 12000
SELECT dept, COUNT(*) AS entries, SUM(cents) AS total_cents
FROM expenses
GROUP BY dept
HAVING SUM(cents) >= 12000
ORDER BY dept;

-- Subtotals and grand total via ROLLUP
SELECT COALESCE(dept, 'ALL DEPTS') AS dept,
       COALESCE(category, 'SUBTOTAL') AS category,
       SUM(cents) AS total_cents
FROM expenses
GROUP BY ROLLUP (dept, category)
ORDER BY dept NULLS LAST, category NULLS LAST;
