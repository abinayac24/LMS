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

#### Example: Filtering, ILIKE, IS DISTINCT FROM and COALESCE

```sql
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
```

Expected output:

```text
 ticket_id |           title           |   owner    
-----------+---------------------------+------------
         1 | Database slow on checkout | Asha
         4 | API timeout retry         | Unassigned
(2 rows)
```

- Ticket 3 matches `priority <= 2 OR title ILIKE '%cloud%'` but is excluded by `status IS DISTINCT FROM 'closed'`.
- Ticket 4 has `status = NULL`, which passes `IS DISTINCT FROM 'closed'` cleanly (whereas `status <> 'closed'` would have dropped it!).
