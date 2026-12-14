CREATE TABLE students (
    student_id integer PRIMARY KEY,          -- surrogate primary key
    name       text NOT NULL,
    email      text NOT NULL UNIQUE          -- natural candidate key
);

CREATE TABLE courses (
    course_code text PRIMARY KEY,            -- natural primary key
    title       text NOT NULL
);

-- Junction table: one row per (student, course) pair.
CREATE TABLE enrolments (
    student_id  integer REFERENCES students (student_id),
    course_code text    REFERENCES courses (course_code),
    PRIMARY KEY (student_id, course_code)
);

INSERT INTO students VALUES
    (1, 'Asha Rao',   'asha@example.edu'),
    (2, 'Ben Okafor', 'ben@example.edu');

INSERT INTO courses VALUES
    ('DB101', 'Databases'),
    ('PH110', 'Mechanics');

INSERT INTO enrolments VALUES
    (1, 'DB101'), (1, 'PH110'), (2, 'DB101');

-- Who takes which course?
SELECT s.name, c.title
FROM enrolments e
JOIN students s ON s.student_id = e.student_id
JOIN courses  c ON c.course_code = e.course_code
ORDER BY s.name, c.title;
