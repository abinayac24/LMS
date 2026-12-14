CREATE TABLE countries (code varchar(2) PRIMARY KEY, name text NOT NULL);
INSERT INTO countries VALUES ('IN', 'India'), ('NG', 'Nigeria');
SELECT code, name FROM countries ORDER BY code;

INSERT INTO countries VALUES ('GBR', 'United Kingdom');
