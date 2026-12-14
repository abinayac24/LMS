-- Unquoted names are folded to lower case.
CREATE TABLE Students (Student_ID integer, Full_Name text);
INSERT INTO STUDENTS (STUDENT_ID, FULL_NAME) VALUES (1, 'Asha Rao');

-- A quoted name keeps its case and may contain a space.
CREATE TABLE "Exam Results" ("Score" integer);
INSERT INTO "Exam Results" ("Score") VALUES (91);

SELECT student_id, full_name FROM students;
SELECT "Score" FROM "Exam Results";

-- What the catalogue actually stored:
SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'public'
ORDER BY table_name;
