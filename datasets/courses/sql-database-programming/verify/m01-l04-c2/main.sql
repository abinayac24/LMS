CREATE TABLE courses (code text, title text);
INSERT INTO courses VALUES ('DB101', 'Databases');

-- Typo: FORM instead of FROM.
SELECT title FORM courses;

SELECT 'this line never runs';
