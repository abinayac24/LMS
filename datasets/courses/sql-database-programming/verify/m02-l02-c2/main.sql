CREATE SCHEMA hr;
CREATE TABLE hr.departments (dept_id integer PRIMARY KEY, name text NOT NULL);
INSERT INTO hr.departments VALUES (1, 'Finance'), (2, 'Research');

-- Without hr in the search path we must qualify the name.
SELECT name FROM hr.departments ORDER BY dept_id;

SET search_path = hr, public;
SELECT name FROM departments ORDER BY dept_id;     -- found through the search path

-- Databases are created at server level.
CREATE DATABASE sql101_m02_demo;
SELECT datname FROM pg_database WHERE datname = 'sql101_m02_demo';
DROP DATABASE sql101_m02_demo;
SELECT count(*) AS still_there FROM pg_database WHERE datname = 'sql101_m02_demo';
