## Learning objectives

- test your understanding of `INSERT`, `RETURNING`, `ON CONFLICT`, `UPDATE ... FROM`, `DELETE`, and `TRUNCATE`.

Answer every question before checking the answer key below.

## Questions

**Q1.** *(Multiple choice (one answer))* What does `RETURNING id` appended to an `INSERT` statement do in PostgreSQL?

- A. Rolls back the insert
- B. Returns the generated id from the INSERT in one round-trip
- C. Requires a PL/pgSQL trigger
- D. Is standard MySQL syntax

**Q2.** *(Multiple choice (one answer))* Inside `ON CONFLICT (sku) DO UPDATE SET ...`, what virtual table holds the incoming proposed row?

- A. NEW
- B. OLD
- C. EXCLUDED
- D. INSERTED

**Q3.** *(True or false)* `ON CONFLICT (email)` works on any text column even if there is no `UNIQUE` constraint or unique index on `email`.

- True
- False

**Q4.** *(Fill in the blank)* To empty a large table quickly by deallocating its storage pages rather than scanning rows, use `______ TABLE logs`.

**Q5.** *(Find the bug)* What mistake does `INSERT INTO users VALUES ('Asha', 'asha@x.test');` carry in production migrations?

**Q6.** *(Multiple choice (one answer))* Which clause lets a PostgreSQL `UPDATE` join against values from a second table?

- A. FROM
- B. USING
- C. JOIN ON
- D. MERGE INTO

**Q7.** *(Short answer)* Why is `WITH d AS (DELETE FROM src WHERE ... RETURNING *) INSERT INTO dst SELECT * FROM d;` safer than separate `INSERT` and `DELETE` queries outside a transaction?

**Q8.** *(Multiple choice (one answer))* What happens when you run `INSERT INTO tbl (sku, qty) VALUES ('A1', 5) ON CONFLICT (sku) DO NOTHING RETURNING *;` and `'A1'` already exists?

- A. It returns the existing row in tbl
- B. It returns 0 rows
- C. It raises a unique_violation error
- D. It overwrites qty with 5

---

## Answer key

Try every question before reading this part.

**Q1.** B (Returns the generated id from the INSERT in one round-trip)  
`RETURNING` sends back the inserted (or modified) column values directly without a separate `SELECT` round-trip.

**Q2.** C (EXCLUDED)  
`EXCLUDED` holds the values from the row that failed to insert due to the conflict.

**Q3.** False  
PostgreSQL needs a unique index or primary/unique constraint on the conflict target to detect conflicts.

**Q4.** TRUNCATE  
`TRUNCATE` removes all rows rapidly without firing row-level `DELETE` triggers.

**Q5.** Omitting the explicit column list `(name, email)` means adding or reordering columns later silently breaks or corrupts the insert.  
Always specify target columns in `INSERT INTO tbl (col1, col2) VALUES (...)`.

**Q6.** A (FROM)  
`UPDATE target SET ... FROM source WHERE target.id = source.id` is PostgreSQL's join-update syntax.

**Q7.** Running both inside a single statement guarantees atomicity — either every moved row is inserted and deleted together, or neither happens.  
Separate statements without a transaction risk duplicating or losing rows on failure.

**Q8.** B (It returns 0 rows)  
Because the insert conflicted and was skipped by `DO NOTHING`, zero rows were modified and `RETURNING *` returns 0 rows.
