## Learning objectives

By the end of this lesson you will be able to:

- break a SQL statement into keywords, identifiers, literals, operators and punctuation,
- explain how PostgreSQL treats the case of unquoted and quoted identifiers,
- write string literals that contain quotes, including dollar-quoted strings,
- follow a consistent naming and formatting style.

## The parts of a statement

```sql
SELECT title, credits * 2 AS doubled FROM courses WHERE code = 'DB101';
```

| Token | Kind |
|---|---|
| `SELECT`, `AS`, `FROM`, `WHERE` | **keywords**: words with a fixed meaning in SQL |
| `title`, `credits`, `doubled`, `courses`, `code` | **identifiers**: names of tables, columns and other objects |
| `2`, `'DB101'` | **literals** (constants): a number and a string |
| `*`, `=` | **operators** |
| `,` `;` `(` `)` | **punctuation**: separators and the statement terminator |

Whitespace (spaces, tabs, newlines) separates tokens and is otherwise ignored, so you can and should spread a
statement over several lines.

## Keywords are case-insensitive

`select`, `SELECT` and `SeLeCt` are identical. The convention used in this course, and in most companies, is
upper-case keywords and lower-case names. Pick one style and keep it.

## Identifiers and case folding

Unquoted identifiers are **folded to lower case**. `CREATE TABLE Students` creates a table named `students`,
and `SELECT * FROM STUDENTS` finds it.

A **quoted identifier** (in double quotes) keeps its exact spelling and may contain spaces or reserved
words: `"Student List"`, `"order"`. Once you create a quoted mixed-case name you must quote it **every
time**, which is error-prone. Rules for painless names:

- use lower case letters, digits and underscores (`snake_case`): `order_items`, `created_at`,
- start with a letter, keep it under 63 characters (longer names are truncated),
- avoid reserved words such as `order`, `user`, `table`, `group` (use `orders`, `app_users`),
- prefer plural table names (`students`) and singular column names (`student_id`); the important thing is
  consistency.

Other databases differ here: MySQL uses back-ticks for quoted names and its case rules for table names depend
on the operating system; SQL Server uses square brackets `[Student List]` and is usually case-insensitive.

## String literals

Strings are enclosed in **single quotes**. To put a single quote inside, double it:

```sql
SELECT 'It''s raining';        -- It's raining
```

PostgreSQL also offers:

| Form | Example | Notes |
|---|---|---|
| standard | `'O''Brien'` | the portable form |
| escape string | `E'line1\nline2'` | backslash escapes such as `\n`, `\t` |
| dollar-quoted | `$$It's "fine"$$` or `$tag$...$tag$` | no escaping at all; used for function bodies (module 11) |

## Numeric and other literals

`42` is an integer, `3.14` and `1e3` are numeric. A typed literal puts a type name before a string:
`DATE '2026-01-31'`, or uses the PostgreSQL cast syntax `'2026-01-31'::date`. Booleans are `TRUE` and
`FALSE`, and `NULL` is the missing value.

## Operators and expressions

Arithmetic `+ - * / %`, comparison `= <> != < <= > >=`, logical `AND OR NOT`, and string concatenation
`||`. Integer division truncates: `7 / 2` is `3`, while `7 / 2.0` is `3.5000000000000000`.

## Comments and formatting

```sql
-- single-line comment
/* multi-line
   comment */
```

Format longer statements with one clause per line and indented column lists. Readable SQL is easier to
review and debug, and version-control diffs stay small when each column sits on its own line.

#### Example: Identifier case folding and quoted names

```sql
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
```

Expected output:

```text
 student_id | full_name 
------------+-----------
          1 | Asha Rao
(1 row)

 Score 
-------
    91
(1 row)

  table_name  
--------------
 Exam Results
 students
(2 rows)
```

- `CREATE TABLE Students` stores the name `students`, so `STUDENTS` and `students` both find it.
- `"Exam Results"` keeps the capital letters and the space; it must always be written with double quotes.
- `information_schema.tables` is a standard catalogue view listing tables; `public` is the default schema.

#### Example: String literals and integer division

```sql
SELECT 'It''s raining'               AS doubled_quote,
       $$She said "it's fine"$$       AS dollar_quoted,
       'Data' || 'base'               AS concatenated,
       7 / 2                          AS integer_division,
       7 / 2.0                        AS numeric_division,
       7 % 2                          AS remainder;
```

Expected output:

```text
 doubled_quote |    dollar_quoted     | concatenated | integer_division |  numeric_division  | remainder 
---------------+----------------------+--------------+------------------+--------------------+-----------
 It's raining  | She said "it's fine" | Database     |                3 | 3.5000000000000000 |         1
(1 row)
```

- Two single quotes inside a string produce one quote.
- Inside `$$ ... $$` nothing needs escaping, which is why function bodies use it.
- `||` concatenates strings (MySQL uses `CONCAT()`, SQL Server `+`).
- `7 / 2` divides two integers and truncates to 3; making one operand numeric (`2.0`) gives a numeric result.

## Common mistakes

- **Creating `"CustomerName"` with quotes** and later writing `customername`: the table or column "does not
  exist". Avoid quoted mixed-case names.
- **Using a reserved word as a name** (`CREATE TABLE user`): rename it (`app_users`).
- **Forgetting to double an apostrophe** in `'O'Brien'`: the string ends after `O` and the rest is a syntax
  error.
- **Expecting `7 / 2` to be 3.5**: integer division truncates.

## Key points

- Keywords are case-insensitive; unquoted identifiers fold to lower case; quoted identifiers are exact.
- Strings use single quotes; double an apostrophe or use dollar quoting.
- `||` concatenates; integer division truncates.
