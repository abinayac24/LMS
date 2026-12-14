## Learning objectives

By the end of this lesson you will be able to:

- synthesize core SQL concepts across relational design, querying, window analytics, PL/pgSQL, transactions, and indexing,
- answer high-frequency SQL technical interview questions clearly with PostgreSQL examples,
- apply a pre-production query and schema review checklist before shipping migrations.

## Big-picture SQL & PostgreSQL mental model

1. **Data integrity first**: enforce non-nulls, domain ranges (`CHECK`), uniqueness (including partial unique indexes for soft deletes), and referential policies (`RESTRICT`/`CASCADE`) inside the schema so bad data cannot enter from any service.
2. **Think in sets, not loops**: express filtering, joins, grouping (`FILTER (WHERE ...)`), CTEs, and window rankings (`ROW_NUMBER`, `LAG`) declaratively in SQL rather than pulling thousands of rows into application loops.
3. **Respect three-valued logic (`NULL`)**: use `IS NULL`, `IS DISTINCT FROM`, `COALESCE`, and `NOT EXISTS` (never `NOT IN` on nullable subqueries!).
4. **Design for concurrency and speed**: keep transactions short, use atomic conditional `UPDATE` or `FOR UPDATE SKIP LOCKED`, index leading equality/foreign-key columns, and inspect `EXPLAIN (ANALYZE, BUFFERS)` on real data volumes.

## High-frequency interview topics

- **`WHERE` vs `HAVING`**: `WHERE` filters rows before grouping; `HAVING` filters groups after aggregation.
- **`LEFT JOIN` filter placement**: filtering the right table in `WHERE` turns `LEFT JOIN` into `INNER JOIN`; put optional conditions in `ON`.
- **`ROW_NUMBER` vs `RANK` vs `DENSE_RANK`**: `1,2,3` vs `1,1,3` vs `1,1,2` on ties.
- **Sargability**: avoid wrapping indexed columns in functions like `lower(col)` or `EXTRACT(YEAR FROM d)` unless matching an expression index exists.
- **Triggers vs Procedures**: put table-local normalization/audit logs in triggers, and multi-table transactional workflows (such as transfers or checkout) in stored procedures.

#### Example: Interview synthesis: CTE + window top-1 + EXISTS + FILTER

```sql
CREATE TABLE dept (id integer PRIMARY KEY, name text NOT NULL);
CREATE TABLE emp (id integer PRIMARY KEY, name text NOT NULL, dept_id integer REFERENCES dept (id), salary integer NOT NULL);

INSERT INTO dept VALUES (1, 'Eng'), (2, 'Sales'), (3, 'Legal');
INSERT INTO emp VALUES (10, 'Asha', 1, 180), (11, 'Bilal', 1, 150), (12, 'Cara', 2, 160);

-- Highest earner per department (including empty Legal via LEFT JOIN)
WITH ranked AS (
    SELECT e.dept_id, e.name, e.salary,
           ROW_NUMBER() OVER (PARTITION BY e.dept_id ORDER BY e.salary DESC, e.id) AS rn
    FROM emp e
)
SELECT d.name AS dept, COALESCE(r.name, '(vacant)') AS top_earner, r.salary
FROM dept d
LEFT JOIN ranked r ON r.dept_id = d.id AND r.rn = 1
ORDER BY d.id;
```

Expected output:

```text
 dept  | top_earner | salary 
-------+------------+--------
 Eng   | Asha       |    180
 Sales | Cara       |    160
 Legal | (vacant)   |       
(3 rows)
```

- Combining `ROW_NUMBER()` in a CTE with `LEFT JOIN ranked r ON ... AND r.rn = 1` keeps empty department `'Legal'` cleanly in the result!
