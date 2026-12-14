CREATE TABLE org (
    emp_id     integer PRIMARY KEY,
    name       text NOT NULL,
    manager_id integer REFERENCES org (emp_id),
    dept       text NOT NULL,
    salary     integer NOT NULL
);

INSERT INTO org VALUES
    (1, 'CEO', NULL, 'Exec', 300),
    (2, 'VP Eng', 1, 'Eng', 220),
    (3, 'Asha', 2, 'Eng', 160),
    (4, 'Bilal', 2, 'Eng', 160),
    (5, 'Cara', 3, 'Eng', 130),
    (6, 'Dev', 1, 'Sales', 180);

-- Ex1: top 2 distinct salary tiers per dept
WITH ranked AS (
    SELECT name, dept, salary,
           DENSE_RANK() OVER (PARTITION BY dept ORDER BY salary DESC) AS dr
    FROM org
)
SELECT dept, name, salary, dr FROM ranked WHERE dr <= 2 ORDER BY dept, dr, name;

-- Ex5: recursive subtree under VP Eng (emp_id = 2)
WITH RECURSIVE sub AS (
    SELECT emp_id, name, salary, 0 AS level FROM org WHERE emp_id = 2
    UNION ALL
    SELECT o.emp_id, o.name, o.salary, s.level + 1
    FROM org o JOIN sub s ON o.manager_id = s.emp_id
)
SELECT COUNT(*) AS headcount, SUM(salary) AS subtree_payroll FROM sub;
