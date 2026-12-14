CREATE TABLE departments (
    dept_id integer PRIMARY KEY,
    name    text NOT NULL UNIQUE
);

CREATE TABLE employees (
    emp_id  integer PRIMARY KEY,
    name    text NOT NULL,
    dept_id integer REFERENCES departments (dept_id) ON DELETE SET NULL
);

CREATE TABLE projects (
    proj_id integer PRIMARY KEY,
    dept_id integer NOT NULL REFERENCES departments (dept_id) ON DELETE CASCADE,
    title   text NOT NULL
);

INSERT INTO departments VALUES (1, 'Engineering'), (2, 'TempOps');
INSERT INTO employees VALUES (10, 'Asha', 1), (11, 'Bilal', 2);
INSERT INTO projects VALUES (100, 1, 'Core API'), (101, 2, 'Migration');

DELETE FROM departments WHERE dept_id = 2;

SELECT emp_id, name, dept_id FROM employees ORDER BY emp_id;
SELECT proj_id, dept_id, title FROM projects ORDER BY proj_id;
