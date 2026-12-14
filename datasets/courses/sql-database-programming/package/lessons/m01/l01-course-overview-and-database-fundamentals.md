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
| Join strings | `'a' \|\| 'b'` | `CONCAT('a','b')` | `'a' + 'b'` | `'a' \|\| 'b'` |
| Procedural language | PL/pgSQL | SQL/PSM | T-SQL | none |

## How this course is organised

The 16 modules move from **beginner** (modules 1-6: tables, types, constraints, changing and querying data),
through **intermediate** (7-10: aggregation, joins, subqueries, views, CTEs, window functions) and
**advanced** (11-14: PL/pgSQL, triggers, transactions, design, performance) to **industry readiness**
(15: security, backup, real-world projects) and the **capstone and final assessment** (16).

Each module has a Concepts section, a Practice lesson with exercises and solutions, a quiz and an
assignment. Every example is a complete script that you can run yourself; the next lessons show how.

A quick taste: the script below asks PostgreSQL to compute something. It needs no tables.

#### Example: A first query without tables

```sql
-- SQL can evaluate expressions directly.
SELECT 'Hello, database!' AS greeting,
       2 + 3 * 4          AS arithmetic,
       upper('sql')       AS shouting;
```

Expected output:

```text
     greeting     | arithmetic | shouting 
------------------+------------+----------
 Hello, database! |         14 | SQL
(1 row)
```

- `--` starts a comment that runs to the end of the line.
- `SELECT` evaluates each expression and returns one row with three columns.
- `AS greeting` gives a column its name (an **alias**); without it PostgreSQL invents names such as `?column?`.
- `2 + 3 * 4` follows normal precedence: multiplication first, so the result is 14.
- `upper()` is one of hundreds of built-in functions.
- psql prints the result as an aligned table followed by the row count.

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
