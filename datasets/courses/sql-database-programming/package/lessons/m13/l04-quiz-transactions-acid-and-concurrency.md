## Learning objectives

- test your understanding of ACID, PostgreSQL transactional DDL, `SAVEPOINT`, MVCC, isolation levels, and row locking.

Answer every question before checking the answer key below.

## Questions

**Q1.** *(Multiple choice (one answer))* What does PostgreSQL's MVCC allow during concurrent reads and writes?

- A. Only one SELECT can run at a time
- B. Readers never block writers and writers never block readers
- C. Uncommitted writes are visible to everyone
- D. Tables are locked exclusively on every SELECT

**Q2.** *(True or false)* In PostgreSQL, `CREATE TABLE` and `ALTER TABLE` inside `BEGIN ... ROLLBACK;` are rolled back cleanly.

- True
- False

**Q3.** *(Multiple choice (one answer))* What is PostgreSQL's default transaction isolation level?

- A. READ COMMITTED
- B. READ UNCOMMITTED
- C. REPEATABLE READ
- D. SERIALIZABLE

**Q4.** *(Fill in the blank)* Which `SELECT` locking clause allows worker processes to grab available queue rows without blocking on rows locked by other workers?

**Q5.** *(Find the bug)* Why should your application NEVER keep a PostgreSQL transaction open while making an external HTTP payment API call?

**Q6.** *(Multiple choice (one answer))* How do you guarantee two concurrent transfers `(1 -> 2)` and `(2 -> 1)` never deadlock on row locks?

- A. Use READ UNCOMMITTED
- B. Disable foreign keys
- C. Always acquire row locks in a consistent sorted ID order
- D. Use SAVEPOINT after every update

**Q7.** *(Short answer)* When using `SERIALIZABLE` isolation in PostgreSQL, what must application code be prepared to do if two concurrent transactions conflict?

---

## Answer key

Try every question before reading this part.

**Q1.** B (Readers never block writers and writers never block readers)  
Readers inspect a consistent snapshot of committed row versions while writers create new versions, so readers do not block writers and writers do not block readers.

**Q2.** True  
PostgreSQL supports transactional DDL for almost all schema commands (unlike MySQL/Oracle).

**Q3.** A (READ COMMITTED)  
`READ COMMITTED` is PostgreSQL's default; each statement sees data committed before that statement began.

**Q4.** SKIP LOCKED  
`FOR UPDATE SKIP LOCKED` skips rows currently locked by another transaction.

**Q5.** Holding a transaction open pins row locks and MVCC snapshots for seconds, blocking other writers and delaying autovacuum cleanup.  
Do external I/O outside database transactions; record an idempotent `'pending'` row first, call the API, then commit the status update.

**Q6.** C (Always acquire row locks in a consistent sorted ID order)  
Locking rows in a consistent canonical order (e.g., smaller ID first via `ORDER BY acct_id FOR UPDATE`) eliminates circular lock waits.

**Q7.** Catch serialization failure error (`SQLSTATE 40001`) and retry the entire transaction from the beginning.  
`SERIALIZABLE` aborts one conflicting transaction rather than permitting write skew.
