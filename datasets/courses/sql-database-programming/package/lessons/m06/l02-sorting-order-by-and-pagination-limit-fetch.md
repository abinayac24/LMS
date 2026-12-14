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

#### Example: Multi-column ORDER BY NULLS LAST, FETCH FIRST and keyset page 2

```sql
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
```

Expected output:

```text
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
```

- Ordering by `points DESC, player_id DESC` matches the tuple inequality `(points, player_id) < (95, 3)` cleanly, jumping straight to `(95, 1)` (`nova`) and `(80, 4)` (`apex`).
