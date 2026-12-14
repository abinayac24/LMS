## Learning objectives

By the end of this lesson you will be able to:

- structure complex multi-step queries readably using `WITH` Common Table Expressions (CTEs),
- chain multiple CTEs sequentially instead of nesting unreadable subqueries,
- traverse hierarchical trees and graphs (org charts, category trees, bill of materials) using `WITH RECURSIVE`.

## Named steps with `WITH` CTEs

A CTE gives a clear name to a temporary result set scoped to a single statement:

```sql
WITH paid_orders AS (
    SELECT customer_id, SUM(amount_cents) AS total_cents
    FROM orders WHERE status = 'paid' GROUP BY customer_id
),
ranked AS (
    SELECT customer_id, total_cents, RANK() OVER (ORDER BY total_cents DESC) AS rnk
    FROM paid_orders
)
SELECT * FROM ranked WHERE rnk <= 3;
```

In PostgreSQL 12+, non-recursive CTEs are inlined into the query plan by default unless you write `AS MATERIALIZED` (useful when an expensive subquery is referenced multiple times).

## Hierarchical trees with `WITH RECURSIVE`

A recursive CTE has two parts joined by `UNION ALL`:
1. **Anchor member** (base case): selects root rows (`WHERE parent_id IS NULL`).
2. **Recursive member**: joins the CTE name back to the base table (`JOIN categories c ON c.parent_id = tree.id`) to walk down level by level.

Always guard against cyclic data by tracking a `depth` limit or `path` array (`WHERE NOT (c.id = ANY(tree.path))`) so corrupted cycles cannot loop indefinitely! PostgreSQL 14+ even includes built-in `CYCLE` and `SEARCH DEPTH FIRST` / `SEARCH BREADTH FIRST` clauses for recursive CTEs.

## Real-world application and common mistakes

E-commerce category breadcrumbs, bill-of-materials explosion (computing total screw counts across nested subassemblies), and organizational reporting trees rely on `WITH RECURSIVE`. A common mistake in non-recursive CTEs is forgetting that `WITH` separates multiple CTEs with **commas** (`WITH a AS (...), b AS (...) SELECT ...`), NOT repeated `WITH` keywords! Also remember that each CTE is visible only to CTEs defined *after* it and to the final statement.

#### Example: Chained CTEs and WITH RECURSIVE category tree

```sql
CREATE TABLE categories (
    cat_id    integer PRIMARY KEY,
    name      text NOT NULL,
    parent_id integer REFERENCES categories (cat_id)
);

INSERT INTO categories VALUES
    (1, 'Electronics', NULL),
    (2, 'Computers', 1),
    (3, 'Laptops', 2),
    (4, 'Desktops', 2),
    (5, 'Audio', 1);

WITH RECURSIVE tree AS (
    SELECT cat_id, name, parent_id, 0 AS depth, name::text AS path
    FROM categories
    WHERE parent_id IS NULL
    UNION ALL
    SELECT c.cat_id, c.name, c.parent_id, t.depth + 1, t.path || ' > ' || c.name
    FROM categories c
    JOIN tree t ON t.cat_id = c.parent_id
    WHERE t.depth < 10
)
SELECT cat_id, depth, path
FROM tree
ORDER BY path;
```

Expected output:

```text
 cat_id | depth |                path                
--------+-------+------------------------------------
      1 |     0 | Electronics
      5 |     1 | Electronics > Audio
      2 |     1 | Electronics > Computers
      4 |     2 | Electronics > Computers > Desktops
      3 |     2 | Electronics > Computers > Laptops
(5 rows)
```

- The anchor selects `'Electronics'` at `depth = 0`, and the recursive step expands `'Computers'`, `'Audio'`, `'Laptops'`, and `'Desktops'` while building a breadcrumb `path`.
