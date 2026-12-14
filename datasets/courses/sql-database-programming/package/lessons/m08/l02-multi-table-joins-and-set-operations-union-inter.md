## Learning objectives

By the end of this lesson you will be able to:

- join three or more tables cleanly along foreign-key paths without creating accidental Cartesian fan-outs,
- combine query result sets vertically using `UNION`, `UNION ALL`, `INTERSECT`, and `EXCEPT`,
- explain why `UNION ALL` is faster than `UNION` when duplicates are impossible or desired.

## Joining chains and fan-out awareness

Joining `orders -> order_items -> products` walks cleanly from 1 order to $N$ items to 1 product per item. **Warning:** never join two independent 1-to-many children of the same parent (`customers -> orders` AND `customers -> support_tickets`) in the same flat `SELECT` and then `SUM(orders.total)` — every order gets multiplied by the number of tickets! Aggregate one side first (subquery/CTE) before joining.

## Set operations

While `JOIN` combines columns **horizontally**, set operations stack compatible result sets **vertically** (same number of columns and compatible types):
- **`UNION ALL`**: concatenates all rows as-is (fast, no deduplication sort/hash!).
- **`UNION`**: concatenates and removes duplicate rows.
- **`INTERSECT`**: rows present in both queries.
- **`EXCEPT`**: rows in the first query that are absent from the second.

## Real-world application and common mistakes

Data reconciliation scripts use `EXCEPT` in both directions to compare yesterday's snapshot vs today's snapshot, while activity feeds merge events from multiple tables with `UNION ALL`. Always remember that `ORDER BY` at the end of a `UNION` applies to the **entire combined result**, not just the last `SELECT`. Also remember that `UNION ALL` preserves duplicate rows and avoids an expensive sort/hash pass, so reach for `UNION ALL` whenever the branches are already disjoint (such as `'missing_in_prod'` vs `'extra_in_prod'`). Column names in a `UNION` come from the **first** `SELECT` branch.

#### Example: 3-table join and UNION ALL / EXCEPT reconciliation

```sql
CREATE TABLE authors (author_id integer PRIMARY KEY, name text NOT NULL);
CREATE TABLE books (book_id integer PRIMARY KEY, title text NOT NULL);
CREATE TABLE book_authors (
    book_id   integer REFERENCES books (book_id),
    author_id integer REFERENCES authors (author_id),
    PRIMARY KEY (book_id, author_id)
);

INSERT INTO authors VALUES (1, 'Martin'), (2, 'Fowler');
INSERT INTO books VALUES (10, 'Clean Code'), (11, 'Refactoring'), (12, 'Co-Authored');
INSERT INTO book_authors VALUES (10, 1), (11, 2), (12, 1), (12, 2);

SELECT b.title, STRING_AGG(a.name, ' & ' ORDER BY a.name) AS authors
FROM books b
JOIN book_authors ba ON ba.book_id = b.book_id
JOIN authors a ON a.author_id = ba.author_id
GROUP BY b.book_id, b.title
ORDER BY b.book_id;

-- Set reconciliation: authors in system A vs system B
SELECT name FROM (VALUES ('Martin'), ('Fowler'), ('Knuth')) AS a(name)
EXCEPT
SELECT name FROM authors
ORDER BY name;
```

Expected output:

```text
    title    |     authors     
-------------+-----------------
 Clean Code  | Martin
 Refactoring | Fowler
 Co-Authored | Fowler & Martin
(3 rows)

 name  
-------
 Knuth
(1 row)
```

- `EXCEPT` cleanly identifies `'Knuth'` as present in system A but missing from `authors`.
