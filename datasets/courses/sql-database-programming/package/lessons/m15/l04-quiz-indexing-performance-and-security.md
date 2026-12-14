## Learning objectives

- test your understanding of B-tree/GIN/partial/expression indexes, `EXPLAIN ANALYZE`, sargability, roles, SQL injection, and `pg_dump`.

Answer every question before checking the answer key below.

## Questions

**Q1.** *(Multiple choice (one answer))* Why does `WHERE lower(email) = 'a@b.test'` fail to use a plain `CREATE INDEX idx ON users (email)`?

- A. B-tree indexes do not support text
- B. Wrapping an indexed column in a function prevents plain index lookup
- C. lower() only works in WHERE
- D. PostgreSQL ignores indexes on UNIQUE columns

**Q2.** *(Multiple choice (one answer))* Which PostgreSQL index type accelerates `@>` containment queries on `jsonb` and `text[]` array columns?

- A. BRIN
- B. HASH
- C. GIN
- D. Partial B-tree only

**Q3.** *(True or false)* Running `EXPLAIN ANALYZE DELETE FROM orders;` rolls back the delete automatically when finished.

- True
- False

**Q4.** *(Fill in the blank)* To quote a dynamic table name safely inside PL/pgSQL `EXECUTE format(...)`, use placeholder `______`.

**Q5.** *(Find the bug)* A composite index exists on `(customer_id, created_at)`. Why is `WHERE created_at >= '2026-12-01'` still doing a `Seq Scan`?

**Q6.** *(Multiple choice (one answer))* What is the primary defence against SQL injection in application code?

- A. Parameterized queries ($1, $2)
- B. Escaping quotes with replace() manually
- C. Using views only
- D. Hiding table names

**Q7.** *(Short answer)* Why is a partial index (`WHERE status = 'queued'`) smaller and faster to maintain than a full-table index on `status`?

---

## Answer key

Try every question before reading this part.

**Q1.** B (Wrapping an indexed column in a function prevents plain index lookup)  
Applying `lower()` transforms the column value, preventing plain B-tree lookup unless you build an expression index on `(lower(email))`.

**Q2.** C (GIN)  
GIN (Generalized Inverted Index) indexes keys/elements inside `jsonb`, arrays, and full-text `tsvector` columns.

**Q3.** False  
`EXPLAIN ANALYZE` genuinely executes the statement! Always wrap `EXPLAIN ANALYZE` on DML inside `BEGIN; EXPLAIN ANALYZE ...; ROLLBACK;`.

**Q4.** %I  
`%I` safely quotes SQL identifiers; pass runtime values with `$1` and `USING`.

**Q5.** `created_at` is the second column in the composite index; without `customer_id` (the leading column), a B-tree seek is ineffective.  
Add a separate index on `(created_at)` if queries filter by date alone.

**Q6.** A (Parameterized queries ($1, $2))  
Parameterized queries / prepared statements send SQL structure and parameter values separately so user text can never become SQL syntax.

**Q7.** Because it indexes only the small subset of active queued rows instead of millions of completed historical rows, reducing index size and write overhead.  
Every insert/update of a `'done'` row skips updating the partial index completely.
