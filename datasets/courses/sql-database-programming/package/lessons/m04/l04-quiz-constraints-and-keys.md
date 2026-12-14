## Learning objectives

- test your understanding of `NOT NULL`, `UNIQUE`, `CHECK`, `PRIMARY KEY`, `FOREIGN KEY`, and referential actions.

Answer every question before checking the answer key below.

## Questions

**Q1.** *(Multiple choice (one answer))* What happens when you insert `NULL` into a column declared `age integer CHECK (age >= 18)`?

- A. The INSERT is rejected
- B. The INSERT succeeds because CHECK only rejects FALSE
- C. PostgreSQL converts NULL to 18
- D. The table becomes corrupted

**Q2.** *(Multiple choice (one answer))* Which referential action prevents deleting a parent row while child rows still point to it?

- A. ON DELETE RESTRICT
- B. ON DELETE CASCADE
- C. ON DELETE SET NULL
- D. ON DELETE SET DEFAULT

**Q3.** *(True or false)* PostgreSQL automatically creates an index on every `FOREIGN KEY` column in the child table.

- True
- False

**Q4.** *(Fill in the blank)* In PostgreSQL 16, the SQL-standard syntax for an auto-incrementing integer primary key is `integer GENERATED ALWAYS AS ______ PRIMARY KEY`.

**Q5.** *(Find the bug)* Why does `UNIQUE (email)` fail for a multi-tenant app where two organizations can invite `ops@agency.com`?

**Q6.** *(Multiple choice (one answer))* Which `ON DELETE` option is safest for `customers -> invoices` so financial records are never silently wiped?

- A. ON DELETE CASCADE
- B. ON DELETE SET NULL
- C. ON DELETE RESTRICT
- D. No foreign key at all

**Q7.** *(Short answer)* Why is naming constraints explicitly (`CONSTRAINT chk_total CHECK (...)`) good practice?

---

## Answer key

Try every question before reading this part.

**Q1.** B (The INSERT succeeds because CHECK only rejects FALSE)  
`NULL >= 18` evaluates to `UNKNOWN`, and `CHECK` only rejects `FALSE`. Add `NOT NULL` to forbid `NULL`.

**Q2.** A (ON DELETE RESTRICT)  
`RESTRICT` (and default `NO ACTION`) blocks parent deletion when matching child rows exist.

**Q3.** False  
PostgreSQL automatically indexes `PRIMARY KEY` and `UNIQUE` constraints, NOT child `FOREIGN KEY` columns — add indexes on foreign keys manually when joining or deleting parents frequently.

**Q4.** IDENTITY  
`GENERATED ALWAYS AS IDENTITY` follows the SQL standard and replaces legacy `serial`.

**Q5.** A single-column `UNIQUE (email)` enforces global uniqueness across all tenants; use a composite `UNIQUE (tenant_id, email)` instead.  
Composite unique constraints scope uniqueness to `(tenant_id, email)`.

**Q6.** C (ON DELETE RESTRICT)  
`ON DELETE RESTRICT` prevents deleting a customer who still has invoices.

**Q7.** Named constraints appear clearly in database error messages and let future `ALTER TABLE ... DROP CONSTRAINT name` migrations target them reliably.  
Auto-generated names are harder to debug and migrate.
