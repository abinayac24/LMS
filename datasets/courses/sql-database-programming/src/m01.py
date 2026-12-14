"""Module 1: Getting started with databases and PostgreSQL."""

L_OVERVIEW = {
    "title": "Course Overview and Database Fundamentals",
    "minutes": 35,
    "body": """\
## Learning objectives

By the end of this lesson you will be able to:

- explain what data, a database and a database management system (DBMS) are,
- describe why applications use a DBMS instead of plain files or spreadsheets,
- name the main families of databases and where relational databases fit,
- explain what SQL is and why this course uses PostgreSQL 16,
- describe how the course is organised and what you need before you start.

## Welcome

Almost every application you use stores data somewhere: a banking app stores accounts and transactions, a
shop stores products, customers and orders, a hospital stores patients and appointments. In most of these
systems the data lives in a **relational database**, and the language used to talk to it is **SQL**
(Structured Query Language, pronounced "S-Q-L" or "sequel").

This course takes you from "what is a table?" to designing, programming, tuning and securing a real
database. You will write SQL every step of the way.

## Prerequisites

| You need | Why |
|---|---|
| A computer running Windows 10/11, macOS 12+ or a current Linux distribution | to install PostgreSQL |
| Permission to install software | the installer adds a database service |
| Basic terminal skills (open a terminal, `cd` into a folder, run a command) | to use `psql` |
| No prior programming knowledge | everything is explained from scratch |

## Data, databases and the DBMS

- **Data** is recorded facts: "Asha Rao, born 2004-03-12, enrolled in Physics".
- A **database** is an organised, persistent collection of related data.
- A **database management system (DBMS)** is the software that stores the database on disk and lets many
  users and programs read and change it safely. PostgreSQL, MySQL, SQL Server, Oracle and SQLite are DBMSs.

You never edit the database files directly. You send **requests** (SQL statements) to the DBMS and it does
the work: finding rows, checking rules, writing changes durably and coordinating users.

## Why not just use files or a spreadsheet?

A spreadsheet is fine for one person and a few hundred rows. It breaks down when:

| Problem | What a DBMS provides |
|---|---|
| Two people edit the same data at once | **Concurrency control**: transactions and locking |
| Someone types "twelve" into a price column | **Data types and constraints** reject invalid values |
| The same customer address is copied into 500 rows | **Relationships** let you store a fact once and refer to it |
| The power fails during a save | **Durability**: committed changes survive crashes |
| You need "total sales per region last month" over millions of rows | **Query language and indexes** answer it in milliseconds |
| Only finance may see salaries | **Security**: users, roles and privileges |

## Families of databases

| Family | Data shape | Examples | Typical use |
|---|---|---|---|
| Relational (SQL) | tables of rows and columns, linked by keys | PostgreSQL, MySQL, SQL Server, Oracle, SQLite | business systems, almost everything |
| Document | JSON-like documents | MongoDB | flexible, nested records |
| Key-value | a key mapped to a value | Redis | caches, sessions |
| Wide-column | rows with many sparse columns | Cassandra | huge write-heavy workloads |
| Graph | nodes and edges | Neo4j | networks, recommendations |

Relational databases are the most widely used, and modern ones such as PostgreSQL can also store JSON
documents, so the skills you learn here carry a long way.

## What SQL is

SQL is a **declarative** language: you describe *what* result you want, and the DBMS decides *how* to get
it. Compare:

```sql
-- "Give me the names of students in the Physics programme, alphabetically."
SELECT name
FROM students
WHERE programme = 'Physics'
ORDER BY name;
```

You did not say which file to open or which loop to write. The database's **query planner** chooses the
fastest way. SQL is usually divided into sub-languages:

| Part | Statements | Purpose |
|---|---|---|
| DDL, data definition | `CREATE`, `ALTER`, `DROP` | define tables and other objects |
| DML, data manipulation | `INSERT`, `UPDATE`, `DELETE` | change rows |
| DQL, data query | `SELECT` | read rows |
| DCL, data control | `GRANT`, `REVOKE` | control access |
| TCL, transaction control | `BEGIN`, `COMMIT`, `ROLLBACK` | group changes into transactions |

## Why PostgreSQL 16, and what about other databases?

SQL is an international standard (ISO/IEC 9075), but every product speaks a **dialect**: the core is the
same, details differ. This course uses **PostgreSQL 16**: it is free and open source, runs on every major
operating system, follows the standard closely, and is used by companies of every size. Every example in
the course was run on PostgreSQL 16.

Where the main alternatives differ, lessons point it out. A few examples you will meet later:

| Feature | PostgreSQL | MySQL | SQL Server | SQLite |
|---|---|---|---|---|
| Auto-numbered key | `GENERATED ALWAYS AS IDENTITY` | `AUTO_INCREMENT` | `IDENTITY(1,1)` | `INTEGER PRIMARY KEY` |
| First N rows | `LIMIT n` / `FETCH FIRST n ROWS ONLY` | `LIMIT n` | `TOP (n)` / `FETCH FIRST` | `LIMIT n` |
| Join strings | `'a' \\|\\| 'b'` | `CONCAT('a','b')` | `'a' + 'b'` | `'a' \\|\\| 'b'` |
| Procedural language | PL/pgSQL | SQL/PSM | T-SQL | none |

## How this course is organised

The 16 modules move from **beginner** (modules 1-6: tables, types, constraints, changing and querying data),
through **intermediate** (7-10: aggregation, joins, subqueries, views, CTEs, window functions) and
**advanced** (11-14: PL/pgSQL, triggers, transactions, design, performance) to **industry readiness**
(15: security, backup, real-world projects) and the **capstone and final assessment** (16).

Each module has a Concepts section, a Practice lesson with exercises and solutions, a quiz and an
assignment. Every example is a complete script that you can run yourself; the next lessons show how.

A quick taste: the script below asks PostgreSQL to compute something. It needs no tables.
""",
    "code": [
        {
            "name": "A first query without tables",
            "source": """\
-- SQL can evaluate expressions directly.
SELECT 'Hello, database!' AS greeting,
       2 + 3 * 4          AS arithmetic,
       upper('sql')       AS shouting;
""",
            "output": """\
     greeting     | arithmetic | shouting 
------------------+------------+----------
 Hello, database! |         14 | SQL
(1 row)
""",
            "explain": """\
- `--` starts a comment that runs to the end of the line.
- `SELECT` evaluates each expression and returns one row with three columns.
- `AS greeting` gives a column its name (an **alias**); without it PostgreSQL invents names such as `?column?`.
- `2 + 3 * 4` follows normal precedence: multiplication first, so the result is 14.
- `upper()` is one of hundreds of built-in functions.
- psql prints the result as an aligned table followed by the row count.
""",
        }
    ],
    "after": """\
## Common mistakes

- **Thinking SQL is a programming language like Python.** It is declarative: you describe the result, not
  the steps. Procedural code exists (PL/pgSQL, module 11) but most work is plain queries.
- **Assuming all databases accept the same SQL.** The core is portable; identity columns, date functions and
  limits are not. Note which dialect a tutorial uses.
- **Treating a database like a spreadsheet** with one huge table. You will learn to split data into related
  tables (modules 2 and 13).

## Key points

- A DBMS stores data durably and enforces types, rules, concurrency and security.
- SQL is declarative and split into DDL, DML, DQL, DCL and TCL.
- This course uses PostgreSQL 16; differences in other products are mentioned where they matter.
""",
    "links": [
        ("https://www.postgresql.org/docs/16/tutorial.html", "PostgreSQL 16 Tutorial (PostgreSQL documentation)"),
    ],
}

L_RELATIONAL = {
    "title": "Relational Database Concepts",
    "minutes": 40,
    "body": """\
## Learning objectives

By the end of this lesson you will be able to:

- use the vocabulary of the relational model: table, row, column, schema, domain,
- explain primary keys, candidate keys, natural and surrogate keys,
- explain foreign keys and the three kinds of relationships (one-to-one, one-to-many, many-to-many),
- explain what NULL means,
- describe the ACID properties of transactions.

## Tables, rows and columns

The relational model (Edgar F. Codd, 1970) stores data in **relations**, which SQL calls **tables**.

| Relational term | SQL term | Everyday term |
|---|---|---|
| relation | table | sheet |
| tuple | row | record |
| attribute | column | field |
| domain | data type (+ constraints) | allowed values |
| relation schema | table definition | column headings |

A table for students might look like this:

| student_id | name | email | programme |
|---|---|---|---|
| 1 | Asha Rao | asha@example.edu | Physics |
| 2 | Ben Okafor | ben@example.edu | History |

Important properties:

- Every column has **one data type**: `student_id` is an integer, `email` is text.
- Every value is **atomic**: one email per cell, not a comma-separated list.
- Rows have **no inherent order**. If you want an order, you ask for it with `ORDER BY`.
- A **schema** (in PostgreSQL also a namespace such as `public`) groups tables; a **database** holds schemas.

## Keys

A **key** is a set of columns whose values identify one row.

- A **candidate key** is any minimal set of columns that is unique for every row (`student_id`, and also
  `email`, are candidates).
- The **primary key** is the candidate key you choose as the main identifier. It must be unique and never
  NULL.
- A **natural key** comes from the real world (an email, an ISBN). A **surrogate key** is an artificial
  number generated by the database (`student_id`). Surrogates never change, which makes them convenient;
  you still declare natural keys `UNIQUE` so duplicates cannot sneak in.

## Relationships and foreign keys

A **foreign key** is a column whose values must match a key in another table. It is how tables are linked.

| Relationship | Example | How it is stored |
|---|---|---|
| one-to-many (1:N) | one programme has many students | `students.programme_id` references `programmes` |
| one-to-one (1:1) | one employee has one parking permit | the foreign key is also `UNIQUE` |
| many-to-many (M:N) | students take many courses, courses have many students | a **junction table** `enrolments(student_id, course_id)` |

```text
programmes 1 ──< students 1 ──< enrolments >── 1 courses
```

The database **enforces** foreign keys: you cannot enrol student 99 if there is no student 99. This rule is
called **referential integrity**.

## NULL: the missing value

`NULL` means "unknown or not applicable". It is not zero and not an empty string. Any comparison with NULL
gives *unknown*, so `phone = NULL` is never true; you test with `phone IS NULL`. Module 6 returns to this.

## Transactions and ACID

A **transaction** is a group of statements that succeed or fail together, such as "take 100 from account A
and add 100 to account B". Relational databases guarantee **ACID**:

| Property | Meaning |
|---|---|
| Atomicity | all statements of the transaction happen, or none do |
| Consistency | every transaction moves the database from one valid state to another (constraints hold) |
| Isolation | concurrent transactions do not see each other's half-finished work |
| Durability | once committed, changes survive a crash |

## Seeing it in SQL

The example below builds the three-table student/course design, then asks a question that uses the
relationships. You will learn every statement in detail later; for now, read it as a preview and match each
part to the concepts above.
""",
    "code": [
        {
            "name": "Students, courses and a many-to-many relationship",
            "source": """\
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
""",
            "output": """\
    name    |   title   
------------+-----------
 Asha Rao   | Databases
 Asha Rao   | Mechanics
 Ben Okafor | Databases
(3 rows)
""",
            "explain": """\
- `students` uses a surrogate key (`student_id`) and declares the natural key `email` as `UNIQUE`.
- `courses` uses a natural key, the course code.
- `enrolments` is the junction table of the many-to-many relationship. Its primary key is the **pair**
  `(student_id, course_code)`, so a student cannot be enrolled twice in the same course.
- `REFERENCES` declares the foreign keys; the database refuses an enrolment for a student or course that
  does not exist.
- The `SELECT` follows the relationships with `JOIN` (module 8) and sorts the result with `ORDER BY`.
""",
        },
        {
            "name": "Referential integrity refuses an orphan row",
            "source": """\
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
""",
            "output": """\
 student_id | course_code 
------------+-------------
          1 | DB101
(1 row)

psql:main.sql:17: ERROR:  insert or update on table "enrolments" violates foreign key constraint "enrolments_student_id_fkey"
DETAIL:  Key (student_id)=(99) is not present in table "students".
""",
            "expect_fail": True,
            "check": "lines",
            "explain": """\
- The first enrolment is accepted because student 1 exists, and the `SELECT` shows it.
- The second `INSERT` violates the foreign key. PostgreSQL stops with an `ERROR`, names the constraint
  (`enrolments_student_id_fkey`, generated automatically from table and column) and explains in `DETAIL`.
- psql prefixes the error with the script name and line number (`psql:<file>:<line>:`). In the course's
  test container that is the path shown; on your machine it is the path you ran.
- Because the script runs with `ON_ERROR_STOP=1`, psql stops at the first error and exits with a non-zero
  status. Nothing after the failing statement would run.
""",
        },
    ],
    "after": """\
## Common mistakes

- **Storing lists in one column** ("DB101, PH110"). It breaks searching, counting and integrity; use a
  junction table.
- **Comparing with `= NULL`.** Use `IS NULL` / `IS NOT NULL`.
- **Choosing a primary key that can change**, such as a phone number. Prefer a surrogate key and keep the
  natural key `UNIQUE`.
- **Assuming rows come back in insertion order.** Without `ORDER BY` the order is unspecified.

## Key points

- Tables hold rows; every column has one type and atomic values.
- Primary keys identify rows; foreign keys link tables and enforce referential integrity.
- Many-to-many relationships need a junction table.
- Transactions are atomic, consistent, isolated and durable.
""",
    "links": [
        ("https://www.postgresql.org/docs/16/tutorial-concepts.html", "Concepts (PostgreSQL 16 documentation)"),
        ("https://www.postgresql.org/docs/16/tutorial-fk.html", "Foreign Keys tutorial (PostgreSQL 16 documentation)"),
    ],
}

L_INSTALL = {
    "title": "Installing PostgreSQL 16, psql and pgAdmin",
    "minutes": 45,
    "body": """\
## Learning objectives

By the end of this lesson you will be able to:

- install PostgreSQL 16 from the official sources on Windows, macOS or Linux,
- connect with the `psql` command-line client and use its most important meta-commands,
- connect with pgAdmin, the graphical administration tool,
- check which server version you are running.

## What gets installed

A PostgreSQL installation has two parts:

| Part | What it is |
|---|---|
| **Server** (`postgres`) | a background service that owns the data directory and listens on port **5432** |
| **Clients** | programs that connect to the server: `psql` (terminal), pgAdmin (graphical), your applications |

The installer also creates a database superuser called **`postgres`**. You choose its password during
installation; write it down.

Always download from the official pages linked below this lesson. Third-party "SQL tool bundles" are
unnecessary and can be unsafe.

## Windows

1. Open the PostgreSQL download page for Windows and follow the link to the installer for **version 16**
   (packaged by EDB for the PostgreSQL project).
2. Run the installer. Keep the default components: *PostgreSQL Server*, *pgAdmin 4*, *Command Line Tools*.
   *Stack Builder* is optional.
3. Keep the default data directory and port **5432**, set the password for the `postgres` user and choose
   your locale (the default is fine).
4. After installation, open **SQL Shell (psql)** from the Start menu, press Enter to accept the defaults
   for server, database, port and user, and type the password.
5. Optional: add `C:\\Program Files\\PostgreSQL\\16\\bin` to your `PATH` so that `psql` works in any
   terminal (PowerShell or Command Prompt).

## macOS

Two official options are listed on the PostgreSQL macOS download page:

- **Interactive installer** (EDB): the same steps as on Windows; it installs the server, pgAdmin and
  command-line tools.
- **Postgres.app**: a single application you drag into *Applications*. Start it, click *Initialize*, and
  add its `bin` folder to your `PATH` as its documentation describes.

Developers who use Homebrew often run `brew install postgresql@16`; that works too, but the two options
above are the ones the PostgreSQL project links to directly.

## Linux

Most distributions ship PostgreSQL, but the version may be old. The PostgreSQL download page for Linux
explains how to add the official **PGDG** repository for your distribution and install version 16. On
Debian/Ubuntu the result is typically:

```text
sudo apt install postgresql-16
sudo -u postgres psql
```

On Linux the server runs as the operating-system user `postgres`; `sudo -u postgres psql` connects as the
database user of the same name without a password (so-called *peer* authentication).

## Optional: Docker

If you already use Docker, the official image gives you a disposable server in one command:

```text
docker run --name pg16 -e POSTGRES_PASSWORD=secret -p 5432:5432 -d postgres:16
docker exec -it pg16 psql -U postgres
```

This is exactly how the course's examples were tested.

## Connecting with psql

```text
psql -h localhost -p 5432 -U postgres -d postgres
```

| Option | Meaning |
|---|---|
| `-h` | host name of the server (`localhost` for your machine) |
| `-p` | port, 5432 by default |
| `-U` | database user name |
| `-d` | database to connect to |
| `-f file.sql` | run the statements in a file and exit |
| `-X` | do not read your personal `~/.psqlrc` start-up file |

At the prompt (`postgres=#`) you type SQL ending in `;`, or **meta-commands**, which start with a backslash
and are handled by psql itself, not the server:

| Meta-command | Purpose |
|---|---|
| `\\l` | list databases |
| `\\c dbname` | connect to another database |
| `\\dt` | list tables |
| `\\d name` | describe a table (columns, types, indexes, constraints) |
| `\\dn`, `\\df`, `\\dv` | list schemas, functions, views |
| `\\i file.sql` | run a file |
| `\\x` | toggle expanded (vertical) display |
| `\\timing` | show how long each statement takes |
| `\\?` and `\\h SELECT` | help for meta-commands and for SQL statements |
| `\\q` | quit |

## Connecting with pgAdmin

pgAdmin 4 is a browser-based administration tool installed with the Windows and macOS installers (or
downloadable separately from the pgAdmin project).

1. Start pgAdmin and set a master password when asked (it protects saved connection passwords).
2. Right-click *Servers* > *Register* > *Server*. Name: `Local PG16`. On the *Connection* tab: host
   `localhost`, port `5432`, user `postgres`, your password.
3. Expand the server > *Databases* > `postgres`. Open *Tools* > *Query Tool*, type a query and press F5.

pgAdmin is convenient for browsing objects and viewing data. This course uses `psql` for examples because
its output is plain text that you can compare exactly.

## Checking your version

The query below returns the major version number of the server as an integer. On a correct installation it
prints 16.
""",
    "code": [
        {
            "name": "Check the server major version",
            "source": """\
-- server_version_num is e.g. 160004 for 16.4; dividing by 10000 keeps the major version.
SELECT current_setting('server_version_num')::integer / 10000 AS major_version;

-- The database encoding should be UTF8 so any language's text can be stored.
SELECT pg_encoding_to_char(encoding) AS encoding
FROM pg_database
WHERE datname = current_database();
""",
            "output": """\
 major_version 
---------------
            16
(1 row)

 encoding 
----------
 UTF8
(1 row)
""",
            "explain": """\
- `current_setting('server_version_num')` returns a setting as text; `::integer` converts (casts) it.
- Integer division `/ 10000` drops the minor version, so the result does not depend on the patch level.
- `pg_database` is a **system catalogue** table describing every database; `current_database()` is the one
  you are connected to.
- `pg_encoding_to_char` turns the internal encoding number into its name. `UTF8` is the default for new
  installations and the right choice.
- `SELECT version();` shows the full version string, including the operating system; it differs from machine
  to machine, which is why the example uses the numeric setting.
""",
        }
    ],
    "after": """\
## Common mistakes

- **Forgetting the `postgres` password.** On Windows/macOS you set it in the installer; keep it in a password
  manager.
- **"psql: command not found"**: the `bin` folder is not on your `PATH`. Use the *SQL Shell (psql)* shortcut
  or add the folder to `PATH`.
- **Port 5432 already in use**: another PostgreSQL (or Docker container) is running. Stop it or choose port
  5433 and pass `-p 5433`.
- **Typing a meta-command with a semicolon** (`\\dt;`) usually works, but SQL without a semicolon does not
  run: psql waits for more input (the prompt changes to `postgres-#`). Type `;` and press Enter.

## Key points

- Install from the official PostgreSQL download pages; the server listens on port 5432.
- `psql` runs SQL and backslash meta-commands; pgAdmin offers a graphical interface.
- `\\d table`, `\\dt`, `\\l`, `\\c` and `\\q` are the meta-commands you will use most.
""",
    "links": [
        ("https://www.postgresql.org/download/", "Downloads (PostgreSQL)"),
        ("https://www.postgresql.org/download/windows/", "Windows installers (PostgreSQL)"),
        ("https://www.postgresql.org/download/macosx/", "macOS packages (PostgreSQL)"),
        ("https://www.postgresql.org/download/linux/", "Linux downloads (PostgreSQL)"),
        ("https://www.postgresql.org/docs/16/app-psql.html", "psql reference (PostgreSQL 16 documentation)"),
    ],
}

L_FIRST = {
    "title": "Your First SQL Script and Running the Course Examples",
    "minutes": 40,
    "body": """\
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
\\c sqlcourse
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
""",
    "code": [
        {
            "name": "Create, fill and query a table",
            "source": """\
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
""",
            "output": """\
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
""",
            "explain": """\
- `CREATE TABLE courses (...)` defines a table with three columns and their data types.
- One `INSERT` adds three rows; the column list `(code, title, credits)` states which value goes where.
- The first `SELECT` lists every row sorted by `code` (alphabetical order of the text).
- The second `SELECT` filters with `WHERE credits >= 3` and sorts by title. Two rows qualify.
- psql prints each result followed by a blank line; with `-q` no `CREATE TABLE`/`INSERT` tags appear.
""",
        },
        {
            "name": "Reading a syntax error",
            "source": """\
CREATE TABLE courses (code text, title text);
INSERT INTO courses VALUES ('DB101', 'Databases');

-- Typo: FORM instead of FROM.
SELECT title FORM courses;

SELECT 'this line never runs';
""",
            "output": """\
psql:main.sql:5: ERROR:  syntax error at or near "courses"
LINE 1: SELECT title FORM courses;
                          ^
""",
            "expect_fail": True,
            "check": "lines",
            "explain": """\
- The table and row are created without problems.
- `SELECT title FORM courses` is parsed as "select the column `title`, aliased as `FORM`", and then
  `courses` cannot be understood, so PostgreSQL reports `syntax error at or near "courses"`.
- `LINE 1:` repeats the statement and the caret `^` points at where the parser gave up. The real mistake is
  often just **before** the caret (here: `FORM`).
- With `ON_ERROR_STOP=1`, psql stops; the last `SELECT` is never executed and psql exits with status 3.
- Without `ON_ERROR_STOP`, psql would print the error and continue, which in a long script can hide problems.
""",
        },
    ],
    "after": """\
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
""",
    "links": [
        ("https://www.postgresql.org/docs/16/sql-syntax-lexical.html", "Lexical Structure of SQL (PostgreSQL 16 documentation)"),
    ],
}

L_PRACTICE = {
    "title": "Practice: Getting Started with SQL",
    "minutes": 50,
    "body": """\
## Learning objectives

- Practise running scripts and reading output and errors.
- Translate simple real-world descriptions into tables, keys and relationships.

Work in a fresh database for each exercise (`dropdb --if-exists`, `createdb`), as described in the previous
lesson. Try every exercise before reading the solution.

## Beginner

**Exercise 1: expressions.** Write one `SELECT` that returns three columns: your name in upper case
(`upper`), the length of your name (`length('...')`), and `17 % 5` (the remainder). Name the columns
`name_upper`, `name_length` and `remainder`.

**Exercise 2: vocabulary.** For a table `books(isbn, title, author, published_year)`: name a natural key,
suggest a surrogate key, and say which columns a borrowing system would need in a second table
`loans` to link a loan to a book.

## Intermediate

**Exercise 3: model relationships.** For each pair, say whether the relationship is one-to-one,
one-to-many or many-to-many, and where the foreign key goes:
(a) country and capital city, (b) customer and order, (c) actor and film, (d) order and invoice
(each order produces at most one invoice).

**Exercise 4: a small catalogue.** Create a table `products(sku, name, price)` with three products of your
choice and list them sorted by price, highest first (`ORDER BY price DESC`).

## Advanced

**Exercise 5: the many-to-many design.** A gym has members and classes; a member can book many classes and a
class has many members. Write the three `CREATE TABLE` statements with primary and foreign keys, insert two
members, two classes and three bookings, and list member name and class name sorted by member then class.

## Debugging exercise

The script below should list the two courses but fails. Find **three** problems before running it.

```sql
CREATE TABLE courses (code text, title text)
INSERT INTO courses VALUES ('DB101', "Databases"), ('PH110', 'Mechanics');
SELECT * FROM course ORDER BY code;
```

## Real-world scenario

A dentist's practice keeps appointments in a spreadsheet with the columns *Patient name, Patient phone,
Dentist name, Date, Time, Treatment*. Patients phone in to change their number, and the receptionist must
update it in every row. Explain which DBMS features from this module solve the problems they have, and
sketch which tables you would create.

## Solutions

Exercise 1 and Exercise 4 are scripts; their solutions are runnable examples below. The rest:

- **Exercise 2**: natural key `isbn`; surrogate key `book_id integer`; `loans` needs `book_id` (foreign key
  to `books`), plus who borrowed it and when.
- **Exercise 3**: (a) one-to-one, foreign key `capital_city_id` in `countries` with `UNIQUE`;
  (b) one-to-many, `orders.customer_id`; (c) many-to-many, junction table `film_actors(film_id, actor_id)`;
  (d) one-to-one, `invoices.order_id` with `UNIQUE`.
- **Exercise 5**: see the runnable solution below.
- **Debugging**: (1) the `CREATE TABLE` is missing its semicolon, so `INSERT` becomes part of it;
  (2) `"Databases"` uses double quotes, which means a column name; use `'Databases'`; (3) the table is
  `courses`, not `course`.
- **Scenario**: duplicated phone numbers cause update anomalies; store patients once in `patients` (with a
  surrogate key and the phone), dentists in `dentists`, and `appointments(patient_id, dentist_id,
  starts_at, treatment)` with foreign keys. Changing a phone number then means updating one row. Constraints
  stop impossible values, and concurrency control lets two receptionists book at once safely.
""",
    "code": [
        {
            "name": "Solution: expressions",
            "source": """\
SELECT upper('Maya Lin')   AS name_upper,
       length('Maya Lin')  AS name_length,
       17 % 5              AS remainder;
""",
            "output": """\
 name_upper | name_length | remainder 
------------+-------------+-----------
 MAYA LIN   |           8 |         2
(1 row)
""",
            "explain": "`length` counts characters including the space, so `Maya Lin` has 8. `%` is the remainder operator.",
        },
        {
            "name": "Solution: product catalogue sorted by price",
            "source": """\
CREATE TABLE products (sku text, name text, price numeric(8,2));

INSERT INTO products VALUES
    ('KB-01', 'Keyboard', 49.90),
    ('MS-02', 'Mouse',    19.50),
    ('MN-03', 'Monitor', 189.00);

SELECT sku, name, price
FROM products
ORDER BY price DESC;
""",
            "output": """\
  sku  |   name   | price  
-------+----------+--------
 MN-03 | Monitor  | 189.00
 KB-01 | Keyboard |  49.90
 MS-02 | Mouse    |  19.50
(3 rows)
""",
            "explain": "`numeric(8,2)` stores exact money values with two decimals (module 3). `DESC` sorts descending.",
        },
        {
            "name": "Solution: gym bookings",
            "source": """\
CREATE TABLE members (
    member_id integer PRIMARY KEY,
    name      text NOT NULL
);

CREATE TABLE gym_classes (
    class_id integer PRIMARY KEY,
    name     text NOT NULL
);

CREATE TABLE bookings (
    member_id integer REFERENCES members (member_id),
    class_id  integer REFERENCES gym_classes (class_id),
    PRIMARY KEY (member_id, class_id)
);

INSERT INTO members VALUES (1, 'Leila'), (2, 'Tom');
INSERT INTO gym_classes VALUES (10, 'Spin'), (20, 'Yoga');
INSERT INTO bookings VALUES (1, 10), (1, 20), (2, 20);

SELECT m.name AS member, c.name AS class
FROM bookings b
JOIN members m     ON m.member_id = b.member_id
JOIN gym_classes c ON c.class_id = b.class_id
ORDER BY m.name, c.name;
""",
            "output": """\
 member | class 
--------+-------
 Leila  | Spin
 Leila  | Yoga
 Tom    | Yoga
(3 rows)
""",
            "explain": "The junction table `bookings` holds one row per member/class pair; its composite primary key prevents double booking.",
        },
    ],
}

L_QUIZ = {
    "title": "Quiz: Databases and PostgreSQL Basics",
    "minutes": 20,
    "body": """\
## Learning objectives

- Check your understanding of database fundamentals, relational concepts, installation and running scripts.

Answer every question, then compare with the answer key at the end.
""",
    "quiz": [
        {"type": "mcq", "q": "Which statement best describes a DBMS?",
         "options": ["A file format for spreadsheets", "Software that stores data and lets many users query and change it safely",
                     "A programming language", "A backup tool"],
         "answer": 1, "explain": "A database management system manages storage, concurrency, integrity, security and querying."},
        {"type": "mcq", "q": "Which SQL sub-language does `CREATE TABLE` belong to?",
         "options": ["DML", "DQL", "DDL", "DCL"], "answer": 2,
         "explain": "Data Definition Language defines objects: CREATE, ALTER, DROP."},
        {"type": "multi", "q": "Which are ACID properties? (choose all that apply)",
         "options": ["Atomicity", "Availability", "Isolation", "Durability", "Distribution"], "answer": [0, 2, 3],
         "explain": "ACID = Atomicity, Consistency, Isolation, Durability. Availability and distribution are not part of it."},
        {"type": "truefalse", "q": "Rows of a table are always returned in the order they were inserted.", "answer": False,
         "explain": "Row order is unspecified unless you use ORDER BY."},
        {"type": "mcq", "q": "Students take many courses and courses have many students. How is this stored?",
         "options": ["A course_list text column in students", "A foreign key in courses", "A junction table with two foreign keys", "Two primary keys in one table"],
         "answer": 2, "explain": "A many-to-many relationship needs a junction (link) table such as enrolments(student_id, course_id)."},
        {"type": "fill", "q": "To test whether a column has no value you write `phone ____ NULL`.", "answer": "IS",
         "explain": "Comparisons with = NULL are never true; IS NULL is the correct test."},
        {"type": "output", "q": "What does this script print in the `result` column?", "code": "SELECT 2 + 3 * 4 AS result;",
         "answer": "14", "explain": "Multiplication binds tighter than addition: 3 * 4 = 12, plus 2 = 14."},
        {"type": "debug", "q": "Why does this statement fail, and how do you fix it?",
         "code": "SELECT * FROM courses WHERE title = \"Databases\";",
         "answer": "Double quotes denote an identifier, so PostgreSQL looks for a column named Databases. Use single quotes: 'Databases'.",
         "explain": "In SQL, single quotes delimit string literals, double quotes delimit names."},
        {"type": "short", "q": "What does the psql option `-v ON_ERROR_STOP=1` do, and why is it useful in scripts?",
         "answer": "It makes psql stop at the first error (and exit with a non-zero status) instead of continuing with later statements.",
         "explain": "Continuing after an error can run later statements against a half-built database and hide the original problem."},
        {"type": "mcq", "q": "Which default port does PostgreSQL listen on?",
         "options": ["3306", "1433", "5432", "8080"], "answer": 2,
         "explain": "5432 is PostgreSQL's default; 3306 is MySQL and 1433 is SQL Server."},
    ],
}

L_ASSIGN = {
    "title": "Assignment: A Personal Book Collection Database",
    "minutes": 60,
    "body": """\
## Learning objectives

- Turn a short description into tables with keys and a relationship.
- Write, run and check a complete SQL script.
""",
    "assignment": {
        "title": "A personal book collection",
        "brief": """\
You keep a collection of books and lend them to friends. Build a small database for it as a single script
`main.sql` that runs in an empty PostgreSQL 16 database with `psql -X -q -v ON_ERROR_STOP=1 -f main.sql`.
""",
        "requirements": [
            "Create a table `books` with a surrogate integer primary key, title, author and publication year; the title and author must not be empty (use NOT NULL).",
            "Create a table `friends` with an integer primary key and a name.",
            "Create a table `loans` that records which friend borrowed which book, using foreign keys to both tables.",
            "Insert at least four books, two friends and three loans.",
            "Write a query listing every book sorted by author and title.",
            "Write a query listing friend name and borrowed book title, sorted by friend name then title.",
            "Add a comment above each statement explaining what it does.",
        ],
        "rubric": [
            ("Tables created with sensible column types", 20),
            ("Primary and foreign keys declared correctly", 25),
            ("Sample data inserted and script runs without errors in an empty database", 20),
            ("Both queries return the right rows in the right order", 25),
            ("Comments and readable formatting", 10),
        ],
        "hints": [
            "Model the loan as its own table: one row per (book, friend).",
            "Use `ORDER BY author, title` for the first report.",
            "Join `loans` to `friends` and `books` the same way as the student/course example.",
        ],
        "solution": {
            "name": "Reference solution: book collection",
            "source": """\
-- Books I own.
CREATE TABLE books (
    book_id        integer PRIMARY KEY,
    title          text    NOT NULL,
    author         text    NOT NULL,
    published_year integer
);

-- Friends who borrow books.
CREATE TABLE friends (
    friend_id integer PRIMARY KEY,
    name      text    NOT NULL
);

-- One row per loan; both columns reference the tables above.
CREATE TABLE loans (
    book_id   integer NOT NULL REFERENCES books (book_id),
    friend_id integer NOT NULL REFERENCES friends (friend_id),
    PRIMARY KEY (book_id, friend_id)
);

-- Sample data.
INSERT INTO books VALUES
    (1, 'Pride and Prejudice', 'Jane Austen', 1813),
    (2, 'Emma', 'Jane Austen', 1815),
    (3, 'Things Fall Apart', 'Chinua Achebe', 1958),
    (4, 'The Left Hand of Darkness', 'Ursula K. Le Guin', 1969);

INSERT INTO friends VALUES (1, 'Priya'), (2, 'Daniel');

INSERT INTO loans VALUES (1, 1), (3, 1), (4, 2);

-- Report 1: the collection, by author and title.
SELECT author, title, published_year
FROM books
ORDER BY author, title;

-- Report 2: who has which book.
SELECT f.name AS friend, b.title
FROM loans l
JOIN friends f ON f.friend_id = l.friend_id
JOIN books   b ON b.book_id = l.book_id
ORDER BY f.name, b.title;
""",
            "output": """\
      author       |           title           | published_year 
-------------------+---------------------------+----------------
 Chinua Achebe     | Things Fall Apart         |           1958
 Jane Austen       | Emma                      |           1815
 Jane Austen       | Pride and Prejudice       |           1813
 Ursula K. Le Guin | The Left Hand of Darkness |           1969
(4 rows)

 friend |           title           
--------+---------------------------
 Daniel | The Left Hand of Darkness
 Priya  | Pride and Prejudice
 Priya  | Things Fall Apart
(3 rows)
""",
            "explain": """\
- The two reports use `ORDER BY` so the output is the same on every run.
- A real lending system would also record the loan date and return date; module 3 introduces the `date` type.
""",
        },
    },
}

MODULE = {
    "title": "Getting Started with Databases and PostgreSQL",
    "description": "What databases and SQL are, relational concepts, installing PostgreSQL 16 with psql and pgAdmin, and running your first scripts.",
    "sections": [
        {"title": "Concepts", "description": "Database fundamentals, the relational model and setting up PostgreSQL 16.",
         "lessons": [L_OVERVIEW, L_RELATIONAL, L_INSTALL, L_FIRST]},
        {"title": "Practice", "description": "Exercises on running scripts and modelling simple data.", "lessons": [L_PRACTICE]},
        {"title": "Assessment", "description": "Quiz and assignment for module 1.", "lessons": [L_QUIZ, L_ASSIGN]},
    ],
}
