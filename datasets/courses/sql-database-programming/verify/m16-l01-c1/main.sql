CREATE TABLE dept (id integer PRIMARY KEY, name text NOT NULL);
CREATE TABLE emp (id integer PRIMARY KEY, name text NOT NULL, dept_id integer REFERENCES dept (id), salary integer NOT NULL);

INSERT INTO dept VALUES (1, 'Eng'), (2, 'Sales'), (3, 'Legal');
INSERT INTO emp VALUES (10, 'Asha', 1, 180), (11, 'Bilal', 1, 150), (12, 'Cara', 2, 160);

-- Highest earner per department (including empty Legal via LEFT JOIN)
WITH ranked AS (
    SELECT e.dept_id, e.name, e.salary,
           ROW_NUMBER() OVER (PARTITION BY e.dept_id ORDER BY e.salary DESC, e.id) AS rn
    FROM emp e
)
SELECT d.name AS dept, COALESCE(r.name, '(vacant)') AS top_earner, r.salary
FROM dept d
LEFT JOIN ranked r ON r.dept_id = d.id AND r.rn = 1
ORDER BY d.id;
