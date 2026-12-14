CREATE TABLE courses (
    course_code text PRIMARY KEY,
    title       text NOT NULL,
    credits     integer NOT NULL,
    prereq_code text REFERENCES courses (course_code)
);

CREATE TABLE students (
    student_id integer PRIMARY KEY,
    name       text NOT NULL
);

CREATE TABLE enrolments (
    student_id  integer REFERENCES students (student_id),
    course_code text    REFERENCES courses (course_code),
    grade       text,
    PRIMARY KEY (student_id, course_code)
);

INSERT INTO courses VALUES
    ('SQL-101', 'SQL Foundations', 4, NULL),
    ('SQL-201', 'Query Tuning', 4, 'SQL-101'),
    ('PY-101', 'Python Basics', 3, NULL),
    ('DB-301', 'Distributed DB', 4, 'SQL-201');

INSERT INTO students VALUES (1, 'Asha'), (2, 'Bilal'), (3, 'Cara'), (4, 'Dev');
INSERT INTO enrolments VALUES
    (1, 'SQL-101', 'A'),
    (2, 'SQL-101', 'B'),
    (1, 'SQL-201', NULL),
    (3, 'PY-101', 'A');

-- Query 1: courses with enrolled count (including 0 for DB-301)
SELECT c.course_code, c.title, COUNT(e.student_id) AS enrolled
FROM courses c
LEFT JOIN enrolments e ON e.course_code = c.course_code
GROUP BY c.course_code, c.title
ORDER BY c.course_code;

-- Query 2: self-join for prerequisites
SELECT c.course_code, c.title, COALESCE(p.title, 'None') AS prerequisite
FROM courses c
LEFT JOIN courses p ON p.course_code = c.prereq_code
ORDER BY c.course_code;

-- Query 3: students not enrolled in SQL-201
SELECT student_id FROM students
EXCEPT
SELECT student_id FROM enrolments WHERE course_code = 'SQL-201'
ORDER BY student_id;
