CREATE TABLE enrolments (
    course_code text NOT NULL,
    student     text NOT NULL,
    score       integer NOT NULL
);

INSERT INTO enrolments VALUES
    ('SQL-101', 'Asha', 92),
    ('SQL-101', 'Bilal', 54),
    ('SQL-101', 'Cara', 81),
    ('JS-101', 'Asha', 88),
    ('JS-101', 'Dev', 49);

SELECT course_code,
       COUNT(*) AS total_students,
       COUNT(*) FILTER (WHERE score >= 60) AS passed,
       COUNT(*) FILTER (WHERE score < 60) AS failed,
       ROUND(AVG(score), 1) AS avg_score
FROM enrolments
GROUP BY course_code
HAVING COUNT(*) >= 2
ORDER BY course_code;

SELECT CASE WHEN GROUPING(course_code) = 1 THEN 'ALL COURSES' ELSE course_code END AS course,
       COUNT(*) AS enrolments,
       SUM(score) AS sum_scores
FROM enrolments
GROUP BY ROLLUP (course_code)
ORDER BY GROUPING(course_code), course_code;
