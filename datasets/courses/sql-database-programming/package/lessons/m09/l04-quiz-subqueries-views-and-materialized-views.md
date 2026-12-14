## Learning objectives

- test your understanding of scalar/correlated subqueries, `EXISTS`, `LATERAL`, views, and materialized views.

Answer every question before checking the answer key below.

## Questions

**Q1.** *(Multiple choice (one answer))* Why is `NOT EXISTS` generally safer than `NOT IN (SELECT col FROM ...)`?

- A. NOT EXISTS skips indexes
- B. NOT IN returns 0 rows if any NULL appears in the subquery result
- C. NOT EXISTS removes duplicates automatically
- D. NOT IN is PostgreSQL-only

**Q2.** *(Multiple choice (one answer))* What happens when a scalar subquery inside a `SELECT` list returns 2 rows for an outer row?

- A. It picks the first row
- B. It returns NULL
- C. PostgreSQL raises a runtime error
- D. It duplicates the outer row

**Q3.** *(True or false)* A standard SQL `VIEW` automatically stores a cached copy of its rows on disk.

- True
- False

**Q4.** *(Fill in the blank)* Which join keyword allows a `FROM`-clause subquery to reference columns from preceding tables on the same `FROM` list?

**Q5.** *(Find the bug)* After inserting new rows into the base table, why does `SELECT * FROM mv_sales;` still show yesterday's totals?

**Q6.** *(Multiple choice (one answer))* Which clause lets `REFRESH MATERIALIZED VIEW CONCURRENTLY mv` run without blocking concurrent `SELECT` queries?

- A. A UNIQUE index on the materialized view
- B. A CHECK constraint
- C. A foreign key
- D. A regular non-unique B-tree index

**Q7.** *(Short answer)* How do views help enforce the principle of least privilege?

---

## Answer key

Try every question before reading this part.

**Q1.** B (NOT IN returns 0 rows if any NULL appears in the subquery result)  
If the subquery returns even one `NULL`, `NOT IN` evaluates to `UNKNOWN` for every row and returns zero rows; `NOT EXISTS` handles `NULL` cleanly.

**Q2.** C (PostgreSQL raises a runtime error)  
PostgreSQL raises an error: `more than one row returned by a subquery used as an expression`.

**Q3.** False  
A standard view stores only the query definition; a `MATERIALIZED VIEW` stores cached query results on disk.

**Q4.** LATERAL  
`LEFT JOIN LATERAL (...)` evaluates the subquery per outer row cleanly.

**Q5.** Materialized views store a static snapshot until you run `REFRESH MATERIALIZED VIEW mv_sales;`.  
Standard views reflect live rows; materialized views must be refreshed explicitly.

**Q6.** A (A UNIQUE index on the materialized view)  
PostgreSQL requires at least one `UNIQUE` index on the materialized view to compute concurrent diffs.

**Q7.** A view can project only non-sensitive columns or tenant-filtered rows so reporting roles read the view without receiving `SELECT` access to sensitive base columns.  
PostgreSQL executes views with the view owner's permissions by default (or `security_invoker` when configured).
