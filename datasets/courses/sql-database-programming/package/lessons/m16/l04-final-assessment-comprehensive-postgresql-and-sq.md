## Learning objectives

- verify comprehensive mastery across SQL querying, constraints, joins, CTEs, window functions, PL/pgSQL, triggers, transactions, normalization, indexing, and security.

Attempt every question before checking the answer key below.

## Questions

**Q1.** *(Multiple choice (one answer))* Which expression correctly checks whether nullable `status` differs from `'closed'` (including when `status` is `NULL`)?

- A. status <> 'closed'
- B. status != 'closed'
- C. status IS DISTINCT FROM 'closed'
- D. status NOT IN ('closed')

**Q2.** *(Predict the output)* What does `SELECT COUNT(*), COUNT(x), SUM(x) FROM t;` return when `t` has rows `(10), (NULL), (20)`?

```sql
-- t(x) has 10, NULL, 20
```

**Q3.** *(Multiple choice (one answer))* Where should a filter on a `LEFT JOIN`'s right-hand table (`AND o.status = 'paid'`) go so unmatched left rows are preserved?

- A. In WHERE
- B. In the JOIN ... ON clause
- C. In HAVING
- D. In ORDER BY

**Q4.** *(True or false)* In PostgreSQL, `DROP TABLE` and `CREATE TABLE` executed inside `BEGIN ... ROLLBACK;` are rolled back completely.

- True
- False

**Q5.** *(Fill in the blank)* Which window function assigns consecutive ranks `1, 1, 2` with no gaps when two rows tie for first place?

**Q6.** *(Find the bug)* Why does `SELECT * FROM users WHERE lower(email) = 'a@b.test'` skip a normal index on `users(email)`?

**Q7.** *(Multiple choice (one answer))* Which clause prevents two concurrent workers from locking or claiming the same queued row?

- A. FOR UPDATE SKIP LOCKED
- B. WITH HOLD
- C. ON CONFLICT DO NOTHING
- D. READ UNCOMMITTED

**Q8.** *(True or false)* Using `NOT IN (SELECT dept_id FROM ...)` is safe even if `dept_id` contains `NULL`s.

- True
- False

**Q9.** *(Short answer)* Explain how a partial unique index fixes the soft-delete uniqueness problem (`deleted_at timestamptz`).

**Q10.** *(Short answer)* What is the primary defence against SQL injection in both application code and dynamic PL/pgSQL?

---

## Answer key

Try every question before reading this part.

**Q1.** C (status IS DISTINCT FROM 'closed')  
`IS DISTINCT FROM` treats `NULL` as comparable and evaluates `NULL IS DISTINCT FROM 'closed'` to `TRUE`.

**Q2.** 3, 2, 30  
`COUNT(*)` counts all 3 rows; `COUNT(x)` and `SUM(x)` ignore `NULL`.

**Q3.** B (In the JOIN ... ON clause)  
Placing right-table filters in `ON` preserves unmatched left rows with `NULL`s; placing them in `WHERE` turns the join into an `INNER JOIN`.

**Q4.** True  
PostgreSQL supports transactional DDL.

**Q5.** DENSE_RANK  
`DENSE_RANK()` leaves no gaps on ties, unlike `RANK()` (`1, 1, 3`).

**Q6.** Calling `lower(email)` transforms the indexed column; create an expression index `ON users (lower(email))` to accelerate case-insensitive lookups.  
Keep indexed columns unwrapped in `WHERE` or match them with an expression index.

**Q7.** A (FOR UPDATE SKIP LOCKED)  
`FOR UPDATE SKIP LOCKED` skips rows locked by other active transactions.

**Q8.** False  
A single `NULL` in `NOT IN` makes the entire predicate evaluate to `UNKNOWN`, returning 0 rows; use `NOT EXISTS` instead.

**Q9.** `CREATE UNIQUE INDEX ... ON tbl (email) WHERE deleted_at IS NULL` enforces uniqueness only among active rows, allowing a deleted email to be registered again later.  
Soft-deleted rows stay in the table for history without blocking active uniqueness.

**Q10.** Always separate SQL syntax from data using parameterized queries (`$1, $2`), and use `format('... %I ...', ident) USING val` in dynamic PL/pgSQL.  
Never concatenate user input directly into SQL strings.
