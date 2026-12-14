CREATE TABLE departments (
    dept_code text PRIMARY KEY,
    dept_name text NOT NULL UNIQUE
);

CREATE TABLE students (
    student_id integer PRIMARY KEY,
    name       text NOT NULL
);

CREATE TABLE courses (
    course_code text PRIMARY KEY,
    title       text NOT NULL,
    dept_code   text NOT NULL REFERENCES departments (dept_code)
);

CREATE TABLE enrolments (
    student_id  integer NOT NULL REFERENCES students (student_id),
    course_code text    NOT NULL REFERENCES courses (course_code),
    grade       text,
    PRIMARY KEY (student_id, course_code)
);

INSERT INTO departments VALUES ('CS', 'Computer Science');
INSERT INTO students VALUES (1, 'Asha'), (2, 'Bilal');
INSERT INTO courses VALUES ('SQL-101', 'Databases', 'CS');
INSERT INTO enrolments VALUES (1, 'SQL-101', 'A'), (2, 'SQL-101', 'B+');

SELECT e.student_id, s.name, c.title, d.dept_name, e.grade
FROM enrolments e
JOIN students s ON s.student_id = e.student_id
JOIN courses c ON c.course_code = e.course_code
JOIN departments d ON d.dept_code = c.dept_code
ORDER BY e.student_id;
