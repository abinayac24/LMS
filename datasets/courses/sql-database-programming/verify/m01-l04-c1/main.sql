/* My first script: a tiny course catalogue. */
CREATE TABLE courses (
    code    text,
    title   text,
    credits integer
);

INSERT INTO courses (code, title, credits) VALUES
    ('DB101', 'Databases', 4),
    ('PH110', 'Mechanics', 3),
    ('HI120', 'World History', 2);

SELECT code, title, credits
FROM courses
ORDER BY code;

SELECT title
FROM courses
WHERE credits >= 3
ORDER BY title;
