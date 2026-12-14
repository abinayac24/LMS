from h import C, L, M, Q, S, links

L1 = L("SELECT, WHERE, Pattern Matching and Three-Valued Logic", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- filter rows with `WHERE` using comparison operators, `BETWEEN`, `IN`, and boolean precedence (`NOT`, `AND`, `OR`),
- match text patterns with `LIKE` (`%`, `_`), PostgreSQL case-insensitive `ILIKE`, and `ESCAPE`,
- handle `NULL` accurately with `IS NULL`, `IS NOT NULL`, `IS DISTINCT FROM`, and `COALESCE`.

## Boolean logic and operator precedence

SQL evaluates **`NOT` first, then `AND`, then `OR`**. Mixing `AND` and `OR` without parentheses is one of the most common SQL bugs (`WHERE role = 'admin' OR role = 'staff' AND active = true` means `admin` even if inactive!). Always wrap `OR` groups in parentheses: `WHERE (role = 'admin' OR role = 'staff') AND active = true`.

## Three-valued logic (`TRUE`, `FALSE`, `UNKNOWN`)

In SQL, `NULL` means "missing/unknown". Comparing anything to `NULL` with `=`, `<>`, or `<` returns **`UNKNOWN`**, which `WHERE` filters out!
- Use `phone IS NULL` / `phone IS NOT NULL` (never `phone = NULL`).
- Use `status IS DISTINCT FROM 'archived'` when you want `NULL` rows included too (`NULL IS DISTINCT FROM 'archived'` is `TRUE`!).
- Use `COALESCE(nickname, full_name, 'Guest')` to pick the first non-null expression.

## Dialect notes: `LIKE` vs `ILIKE`

Standard SQL `LIKE` is case-sensitive in PostgreSQL (`'A%'` does NOT match `'apple'`). PostgreSQL provides **`ILIKE`** for case-insensitive pattern matching (`WHERE name ILIKE '%cloud%'`). MySQL's `LIKE` is often case-insensitive depending on collation, whereas SQLite `LIKE` is case-insensitive only for ASCII letters. Remember that if you need to match a literal `%` or `_` inside a `LIKE` pattern (such as `'100%'`), escape it with `LIKE '100!%' ESCAPE '!'` so `%` is not treated as a wildcard!
""", code=[
    C("Filtering, ILIKE, IS DISTINCT FROM and COALESCE", r"""
CREATE TABLE tickets (
    ticket_id integer PRIMARY KEY,
    title     text NOT NULL,
    priority  integer NOT NULL,
    assignee  text,
    status    text
);

INSERT INTO tickets VALUES
    (1, 'Database slow on checkout', 1, 'Asha', 'open'),
    (2, 'Fix typo in footer', 3, NULL, 'open'),
    (3, 'CLOUD backup alert', 1, 'Bilal', 'closed'),
    (4, 'API timeout retry', 2, NULL, NULL);

SELECT ticket_id,
       title,
       COALESCE(assignee, 'Unassigned') AS owner
FROM tickets
WHERE (priority <= 2 OR title ILIKE '%cloud%')
  AND status IS DISTINCT FROM 'closed'
ORDER BY ticket_id;
""", output=r"""
 ticket_id |           title           |   owner    
-----------+---------------------------+------------
         1 | Database slow on checkout | Asha
         4 | API timeout retry         | Unassigned
(2 rows)
""", explain=r"""
- Ticket 3 matches `priority <= 2 OR title ILIKE '%cloud%'` but is excluded by `status IS DISTINCT FROM 'closed'`.
- Ticket 4 has `status = NULL`, which passes `IS DISTINCT FROM 'closed'` cleanly (whereas `status <> 'closed'` would have dropped it!).
"""),
], links=links("select", "where"))

L2 = L("Sorting (`ORDER BY`) and Pagination (`LIMIT` / `FETCH`)", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- sort query results by multiple columns and expressions using `ASC`, `DESC`, `NULLS FIRST`, and `NULLS LAST`,
- paginate results deterministically with `LIMIT` / `OFFSET` and SQL-standard `FETCH FIRST n ROWS ONLY`,
- explain why `OFFSET` slows down on deep pages and how **keyset (cursor) pagination** stays fast.

## Deterministic sorting and NULL placement

Without `ORDER BY`, a relational database makes **zero guarantee** about row order! Always include a unique tie-breaker column (such as `ORDER BY score DESC, student_id ASC`) so pagination never skips or duplicates tied rows across pages.

PostgreSQL sorts `NULL`s **last** in ascending order and **first** in descending order by default. Override this explicitly with `ORDER BY due_date ASC NULLS LAST` or `ORDER BY priority DESC NULLS LAST`.

## `LIMIT/OFFSET` vs Keyset Pagination

- `LIMIT 10 OFFSET 20` (or SQL-standard `OFFSET 20 ROWS FETCH NEXT 10 ROWS ONLY`) skips 20 rows and returns 10. Simple for small UI tables, yet `OFFSET 100000` still scans and discards 100,000 rows!
- **Keyset pagination** filters on the last seen key (`WHERE (created_at, id) < ($last_ts, $last_id) ORDER BY created_at DESC, id DESC LIMIT 10`), jumping straight to page $N$ in constant index time.

## Dialect notes

PostgreSQL and SQLite support `LIMIT n OFFSET m`; PostgreSQL also supports standard `FETCH FIRST n ROWS ONLY`. SQL Server uses `TOP (n)` or `OFFSET ... FETCH NEXT ...`. Note that PostgreSQL also supports `FETCH FIRST n ROWS WITH TIES` (when paired with `ORDER BY`) to include extra rows that tie with the last selected row! Remember always to validate user-supplied `LIMIT` values in API endpoints so no caller requests `LIMIT 10000000` by mistake.
""", code=[
    C("Multi-column ORDER BY NULLS LAST, FETCH FIRST and keyset page 2", r"""
CREATE TABLE scores (
    player_id integer PRIMARY KEY,
    handle    text NOT NULL,
    points    integer
);

INSERT INTO scores VALUES
    (1, 'nova', 95),
    (2, 'echo', NULL),
    (3, 'zephyr', 95),
    (4, 'apex', 80),
    (5, 'pulse', 70);

-- Top 3 ranked players with NULLs pushed to the bottom
SELECT player_id, handle, points
FROM scores
ORDER BY points DESC NULLS LAST, player_id ASC
FETCH FIRST 3 ROWS ONLY;

-- Keyset pagination: next page after (points=95, player_id=3)
SELECT player_id, handle, points
FROM scores
WHERE points IS NOT NULL
  AND (points, player_id) < (95, 3)
ORDER BY points DESC, player_id DESC
LIMIT 2;
""", output=r"""
 player_id | handle | points 
-----------+--------+--------
         1 | nova   |     95
         3 | zephyr |     95
         4 | apex   |     80
(3 rows)

 player_id | handle | points 
-----------+--------+--------
         1 | nova   |     95
         4 | apex   |     80
(2 rows)
""", explain=r"""
- Ordering by `points DESC, player_id DESC` matches the tuple inequality `(points, player_id) < (95, 3)` cleanly, jumping straight to `(95, 1)` (`nova`) and `(80, 4)` (`apex`).
"""),
], links=links("select", "where"))

PRACTICE = L("Practice: Querying, Filtering and Sorting", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- combine `WHERE`, `ILIKE`, `BETWEEN`, `IS DISTINCT FROM`, and `COALESCE` accurately,
- write deterministic multi-column sorts with `NULLS LAST` and tie-breakers,
- diagnose `AND`/`OR` precedence bugs and `= NULL` filtering mistakes.

## Exercise 1 (beginner): Filtering ranges and lists

Query products priced between `1000` and `5000` cents in categories `('audio', 'video')` sorted by price descending, then name ascending.

## Exercise 2 (intermediate): Safe NULL replacement and search

Find customers whose `city` is `IS DISTINCT FROM 'Remote'` and whose `name` contains `'ra'` case-insensitively (`ILIKE`).

## Exercise 3 (intermediate): `NOT IN` NULL trap!

Show why `WHERE id NOT IN (1, NULL)` returns **zero rows** (because `x <> NULL` is `UNKNOWN`), whereas `WHERE NOT EXISTS` or `WHERE id IS DISTINCT FROM ...` handles `NULL`s safely.

## Exercise 4 (debugging): Broken AND/OR precedence

```sql
SELECT * FROM users WHERE role = 'admin' OR role = 'editor' AND active = true;
```

Because `AND` binds tighter than `OR`, inactive admins slip through! Wrap the `OR` branch: `WHERE (role = 'admin' OR role = 'editor') AND active = true`.

## Exercise 5 (advanced): Real-world scenario, leaderboard with tie-breaking & keyset page

Sort a leaderboard by `score DESC NULLS LAST, user_id DESC` and fetch page 2 after cursor `(score=90, user_id=4)` using tuple comparison `(score, user_id) < (90, 4)`.

## Self-check challenge

Test rewriting the `NOT IN (1, NULL)` query using `NOT EXISTS` and verify it accurately returns rows `(2)` and `(3)` where `IN`/`NOT IN` silently failed. Check also that `ORDER BY points DESC NULLS LAST, player_id ASC` places `'echo'` (`NULL` points) at the very bottom.
""", code=[
    C("Solutions 1, 2, 3 & 5: filtering, NOT IN trap, keyset pagination", r"""
CREATE TABLE users (
    user_id integer PRIMARY KEY,
    name    text NOT NULL,
    role    text NOT NULL,
    active  boolean NOT NULL,
    city    text,
    score   integer
);

INSERT INTO users VALUES
    (1, 'Asha Rao', 'admin', false, 'Pune', 90),
    (2, 'Bilal', 'editor', true, 'Remote', 95),
    (3, 'Cara', 'admin', true, NULL, 90),
    (4, 'Devraj', 'viewer', true, 'Delhi', 90),
    (5, 'Elena', 'editor', true, 'Berlin', 75);

-- Ex2 + Ex4 fixed precedence + IS DISTINCT FROM
SELECT user_id, name, COALESCE(city, 'Unknown') AS city
FROM users
WHERE (role = 'admin' OR role = 'editor')
  AND active = true
  AND city IS DISTINCT FROM 'Remote'
  AND name ILIKE '%ra%'
ORDER BY user_id;

-- Ex5 keyset page 2 after cursor (score=90, user_id=4) with DESC, DESC
SELECT user_id, name, score
FROM users
WHERE score IS NOT NULL
  AND (score, user_id) < (90, 4)
ORDER BY score DESC, user_id DESC
LIMIT 2;
""", output=r"""
 user_id | name |  city   
---------+------+---------
       3 | Cara | Unknown
(1 row)

 user_id |   name   | score 
---------+----------+-------
       3 | Cara     |    90
       1 | Asha Rao |    90
(2 rows)
""", explain=r"""
- Cara (`role='admin'`, `active=true`, `city=NULL`, `name='Cara'`) matches all four conditions in the first query.
- Keyset cursor `(score, user_id) < (90, 4)` jumps straight to `(90, 3)` (Cara) and `(90, 1)` (Asha) without `OFFSET`.
"""),
])

QUIZ = L("Quiz: Filtering, Sorting and Pagination", 20, r"""
## Learning objectives

- test your understanding of `WHERE` precedence, three-valued logic, `ILIKE`, `COALESCE`, `ORDER BY NULLS`, and keyset pagination.

Answer every question before checking the answer key below.
""", quiz=[
    Q("mcq", "Which operator binds tighter in SQL `WHERE` clauses: `AND` or `OR`?", 0,
      "`AND` has higher precedence than `OR`, so `A OR B AND C` means `A OR (B AND C)`.",
      options=["AND binds tighter than OR", "OR binds tighter than AND", "They have equal precedence left-to-right", "Parentheses are forbidden in WHERE"]),
    Q("output", "How many rows does `SELECT * FROM t WHERE x NOT IN (1, NULL);` return if `t` has rows `(2)` and `(3)`?", "0 rows",
      "`x NOT IN (1, NULL)` means `x <> 1 AND x <> NULL`, which evaluates to `UNKNOWN` for every row, returning 0 rows!",
      code="-- t contains (1), (2), (3)"),
    Q("truefalse", "`NULL IS DISTINCT FROM 'active'` evaluates to `TRUE` in PostgreSQL.", True,
      "`IS DISTINCT FROM` treats `NULL` as a comparable state rather than returning `UNKNOWN`."),
    Q("fill", "To match text case-insensitively in PostgreSQL using `%` and `_` wildcards, replace `LIKE` with `______`.", "ILIKE",
      "`ILIKE` is PostgreSQL's case-insensitive pattern matching operator."),
    Q("mcq", "Where does PostgreSQL place `NULL` values by default when sorting `ORDER BY price DESC`?", 0,
      "In PostgreSQL, `DESC` puts `NULLS FIRST` by default and `ASC` puts `NULLS LAST`; add `NULLS LAST` explicitly when ranking high-to-low.",
      options=["First (before non-null values)", "Last (after non-null values)", "Omitted automatically", "Causes an error"]),
    Q("debug", "Why does `SELECT * FROM orders LIMIT 10 OFFSET 50;` sometimes skip or repeat rows if there is no unique column in `ORDER BY`?",
      "Without a unique tie-breaker in `ORDER BY`, tied rows can be returned in arbitrary order across separate page queries.",
      "Always end `ORDER BY` with a unique column such as `order_id`."),
    Q("short", "Why is keyset pagination preferred over large `OFFSET` values on multi-million-row tables?",
      "Large `OFFSET` forces the database to scan and discard all skipped rows, whereas keyset pagination seeks directly to the cursor position using an index.",
      "Keyset pagination stays $O(\\log N)$ regardless of page depth."),
])

ASSIGN = L("Assignment: Support Ticket Triage & Search Query", 55, r"""
## Learning objectives

- build accurate multi-condition filtering queries combining `ILIKE`, `IN`, `BETWEEN`, `IS DISTINCT FROM`, and `COALESCE`,
- implement deterministic sorting (`NULLS LAST`) and clean pagination,
- avoid `AND`/`OR` precedence traps and `NULL` comparison pitfalls.

## Design notes and edge cases

Create a `support_tickets` table with priority (`1..5`), `assignee` (nullable), `status`, `created_day`, and `subject`. Write three clean triage reports: (1) urgent open/unassigned tickets sorted with `NULLS LAST` and tie-breaker, (2) keyword search across `subject` using `ILIKE`, and (3) deterministic page 2 (`LIMIT 2 OFFSET 2`) of active tickets.
""", assignment={
    "title": "Support ticket triage queries",
    "brief": "Create and seed `support_tickets` and write three triage `SELECT` queries covering `IS DISTINCT FROM`, `COALESCE`, `ILIKE`, `NULLS LAST`, and `LIMIT/OFFSET`.",
    "requirements": [
        "Create `support_tickets (ticket_id PK, subject, priority 1..5, assignee nullable, status, created_day date)`.",
        "Insert at least 6 varied tickets including unassigned (`NULL`) and `'closed'` tickets.",
        "Report 1: Active tickets (`status IS DISTINCT FROM 'closed'`) where `priority <= 2 OR assignee IS NULL`, showing `COALESCE(assignee, 'Unassigned')`, sorted by `priority ASC, created_day ASC, ticket_id ASC`.",
        "Report 2: Case-insensitive search (`ILIKE '%timeout%'`) displaying priority and status.",
        "Report 3: Page 2 (`LIMIT 2 OFFSET 2`) of all tickets sorted by `priority ASC, ticket_id ASC`.",
    ],
    "rubric": [("Schema and varied seed data", 20), ("Correct NULL & precedence handling in Report 1", 30),
               ("ILIKE search in Report 2", 20), ("Deterministic pagination in Report 3", 20),
               ("Comments & readability", 10)],
    "hints": ["Include `ticket_id ASC` at the end of every `ORDER BY` to guarantee deterministic tie-breaking."],
    "solution": C("Ticket triage reference solution", r"""
CREATE TABLE support_tickets (
    ticket_id   integer PRIMARY KEY,
    subject     text    NOT NULL,
    priority    integer NOT NULL CHECK (priority BETWEEN 1 AND 5),
    assignee    text,
    status      text    NOT NULL CHECK (status IN ('open', 'in_progress', 'closed')),
    created_day date    NOT NULL
);

INSERT INTO support_tickets VALUES
    (1, 'Checkout timeout on mobile', 1, 'Asha', 'open', DATE '2026-12-01'),
    (2, 'Update FAQ link', 4, NULL, 'open', DATE '2026-12-02'),
    (3, 'Gateway TIMEOUT under load', 2, 'Bilal', 'in_progress', DATE '2026-12-01'),
    (4, 'Export CSV missing header', 2, NULL, 'open', DATE '2026-12-03'),
    (5, 'Old TLS certificate warning', 1, 'Cara', 'closed', DATE '2026-11-28'),
    (6, 'Dark mode contrast tweak', 5, 'Asha', 'open', DATE '2026-12-04');

-- Report 1: urgent or unassigned active tickets
SELECT ticket_id, priority, COALESCE(assignee, 'Unassigned') AS owner, subject
FROM support_tickets
WHERE status IS DISTINCT FROM 'closed'
  AND (priority <= 2 OR assignee IS NULL)
ORDER BY priority ASC, created_day ASC, ticket_id ASC;

-- Report 2: case-insensitive keyword search
SELECT ticket_id, status, subject
FROM support_tickets
WHERE subject ILIKE '%timeout%'
ORDER BY ticket_id;

-- Report 3: page 2 (rows 3 and 4)
SELECT ticket_id, priority, subject
FROM support_tickets
ORDER BY priority ASC, ticket_id ASC
LIMIT 2 OFFSET 2;
""", output=r"""
 ticket_id | priority |   owner    |          subject           
-----------+----------+------------+----------------------------
         1 |        1 | Asha       | Checkout timeout on mobile
         3 |        2 | Bilal      | Gateway TIMEOUT under load
         4 |        2 | Unassigned | Export CSV missing header
         2 |        4 | Unassigned | Update FAQ link
(4 rows)

 ticket_id |   status    |          subject           
-----------+-------------+----------------------------
         1 | open        | Checkout timeout on mobile
         3 | in_progress | Gateway TIMEOUT under load
(2 rows)

 ticket_id | priority |          subject           
-----------+----------+----------------------------
         3 |        2 | Gateway TIMEOUT under load
         4 |        2 | Export CSV missing header
(2 rows)
""", explain=r"""
- Report 1 excludes ticket 5 (`closed`) and ticket 6 (priority 5 with assigned owner).
- Report 2 matches both lowercase `'timeout'` and uppercase `'TIMEOUT'` via `ILIKE`.
"""),
})

MODULE = M("Querying Data: SELECT, Filtering, Sorting and Pagination", "WHERE conditions, three-valued NULL logic, LIKE/ILIKE, COALESCE, ORDER BY NULLS and LIMIT/keyset pagination.", [
    S("Concepts", "Filtering, NULL logic, sorting and pagination.", [L1, L2]),
    S("Practice", "Exercises on querying and filtering.", [PRACTICE]),
    S("Assessment", "Quiz and assignment for module 6.", [QUIZ, ASSIGN]),
])
