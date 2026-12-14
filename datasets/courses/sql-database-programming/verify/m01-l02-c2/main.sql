CREATE TABLE students (
    student_id integer PRIMARY KEY,
    name       text NOT NULL
);

CREATE TABLE enrolments (
    student_id  integer NOT NULL REFERENCES students (student_id),
    course_code text    NOT NULL
);

INSERT INTO students VALUES (1, 'Asha Rao');
INSERT INTO enrolments VALUES (1, 'DB101');

SELECT * FROM enrolments;

-- Student 99 does not exist: the foreign key rejects the row.
INSERT INTO enrolments VALUES (99, 'DB101');
