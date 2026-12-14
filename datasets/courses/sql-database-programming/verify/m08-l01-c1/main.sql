CREATE TABLE staff (
    emp_id     integer PRIMARY KEY,
    name       text NOT NULL,
    manager_id integer REFERENCES staff (emp_id)
);

CREATE TABLE tasks (
    task_id integer PRIMARY KEY,
    emp_id  integer REFERENCES staff (emp_id),
    done    boolean NOT NULL
);

INSERT INTO staff VALUES (1, 'Asha', NULL), (2, 'Bilal', 1), (3, 'Cara', 1), (4, 'Dev', 2);
INSERT INTO tasks VALUES (10, 2, true), (11, 2, false), (12, 3, true);

-- Self-join: every employee and their manager
SELECT e.name AS employee, COALESCE(m.name, '(CEO)') AS manager
FROM staff e
LEFT JOIN staff m ON m.emp_id = e.manager_id
ORDER BY e.emp_id;

-- LEFT JOIN keeping filter in ON + counting completed tasks per person
SELECT s.name, COUNT(t.task_id) AS completed_tasks
FROM staff s
LEFT JOIN tasks t ON t.emp_id = s.emp_id AND t.done = true
GROUP BY s.emp_id, s.name
ORDER BY s.emp_id;
