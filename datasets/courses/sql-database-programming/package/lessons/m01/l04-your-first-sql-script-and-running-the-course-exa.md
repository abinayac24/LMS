## Learning objectives

By the end of this lesson you will be able to:

- create a practice database with `createdb` or `CREATE DATABASE`,
- write a SQL script file and run it with `psql -f`,
- read psql's aligned output format,
- recognise and read an error message,
- run any example from this course.

## Create a practice database

Never practise in the `postgres` database: it is the default maintenance database. Create your own.
From a terminal:

```text
createdb -U postgres sqlcourse
```

or from inside psql:

```sql
CREATE DATABASE sqlcourse;
\c sqlcourse
```

`createdb` is a small program that simply runs `CREATE DATABASE` for you.

## Write a script

A SQL script is a plain text file, usually with the extension `.sql`, containing statements separated by
semicolons. Use any plain-text editor (VS Code, Notepad++, TextEdit in plain-text mode, nano). Do not use a
word processor: it inserts "smart quotes" that SQL does not accept.

SQL syntax basics you need now:

- A statement ends with `;`. Line breaks and indentation are ignored, so format for readability.
- Keywords are case-insensitive: `select` and `SELECT` are the same. This course writes keywords in upper
  case so they stand out.
- Text values go in **single quotes**: `'Physics'`. Double quotes are for identifiers (names), see module 2.
- `--` starts a comment to the end of the line; `/* ... */` comments a block.

## Run it

```text
psql -X -q -v ON_ERROR_STOP=1 -U postgres -d sqlcourse -f main.sql
```

| Option | Why the course uses it |
|---|---|
| `-X` | ignore your personal settings so output looks like the course's |
| `-q` | quiet: do not print a confirmation such as `CREATE TABLE` or `INSERT 0 1` after each statement |
| `-v ON_ERROR_STOP=1` | stop at the first error instead of carrying on with later statements |
| `-f main.sql` | the file to run |

Without `-q` you would also see the **command tags**: `CREATE TABLE`, `INSERT 0 3` (0 is a historical
field, 3 is the number of rows). They are useful interactively; the course hides them to keep output short.

## Running the course examples

Every example in this course is a complete script:

1. It creates every table it uses and inserts its own data, so it needs an **empty** database.
2. Copy the code into a file called `main.sql` (or download the module's source file from the last lesson of
   each module, where every script is listed under its name).
3. Run it in a new database so tables from a previous example do not clash:

```text
dropdb -U postgres --if-exists sqlex
createdb -U postgres sqlex
psql -X -q -v ON_ERROR_STOP=1 -U postgres -d sqlex -f main.sql
```

Your output should match the "Expected output" shown with the example exactly.

## Reading psql output

A query result is printed in **aligned** format:

```text
 title     | credits
-----------+---------
 Databases |       4
(1 row)
```

- The header row has the column names, then a separator line.
- Text is left-aligned, numbers right-aligned.
- The footer gives the row count. A blank line separates consecutive results.
- An empty text value prints as nothing; a NULL also prints as nothing by default (module 6 shows how to make
  NULLs visible).

The first example creates a table, inserts rows and reads them back.

#### Example: Create, fill and query a table

```sql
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
```

Expected output:

```text
 code  |     title     | credits 
-------+---------------+---------
 DB101 | Databases     |       4
 HI120 | World History |       2
 PH110 | Mechanics     |       3
(3 rows)

   title   
-----------
 Databases
 Mechanics
(2 rows)
```

- `CREATE TABLE courses (...)` defines a table with three columns and their data types.
- One `INSERT` adds three rows; the column list `(code, title, credits)` states which value goes where.
- The first `SELECT` lists every row sorted by `code` (alphabetical order of the text).
- The second `SELECT` filters with `WHERE credits >= 3` and sorts by title. Two rows qualify.
- psql prints each result followed by a blank line; with `-q` no `CREATE TABLE`/`INSERT` tags appear.

#### Example: Reading a syntax error

```sql
CREATE TABLE courses (code text, title text);
INSERT INTO courses VALUES ('DB101', 'Databases');

-- Typo: FORM instead of FROM.
SELECT title FORM courses;

SELECT 'this line never runs';
```

Expected output:

```text
psql:/w/m01-l04-c2/main.sql:5: ERROR:  syntax error at or near "courses"
LINE 1: SELECT title FORM courses;
                          ^
```

- The table and row are created without problems.
- `SELECT title FORM courses` is parsed as "select the column `title`, aliased as `FORM`", and then
  `courses` cannot be understood, so PostgreSQL reports `syntax error at or near "courses"`.
- `LINE 1:` repeats the statement and the caret `^` points at where the parser gave up. The real mistake is
  often just **before** the caret (here: `FORM`).
- With `ON_ERROR_STOP=1`, psql stops; the last `SELECT` is never executed and psql exits with status 3.
- Without `ON_ERROR_STOP`, psql would print the error and continue, which in a long script can hide problems.

## Common mistakes

- **Missing semicolon**: the statement is not sent; in a script, the next statement is glued onto it and
  you get a confusing syntax error.
- **Smart quotes** (`‘Physics’`) copied from a document: SQL requires straight single quotes `'Physics'`.
- **Running an example twice in the same database**: the second `CREATE TABLE` fails with
  `relation "courses" already exists`. Use a fresh database or drop the table first.
- **Using double quotes for text**: `WHERE programme = "Physics"` means "the column named Physics" and fails.

## Key points

- Create your own database for practice; never use `postgres` for experiments.
- Run scripts with `psql -X -q -v ON_ERROR_STOP=1 -f main.sql` in an empty database.
- Read errors from the `ERROR` line, then look at `LINE` and the caret, and at the code just before it.
