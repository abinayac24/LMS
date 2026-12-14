## Learning objectives

- test your understanding of 1NF, 2NF, 3NF, update/insertion/deletion anomalies, generated columns, and partial unique indexes.

Answer every question before checking the answer key below.

## Questions

**Q1.** *(Multiple choice (one answer))* Storing `'python,sql,docker'` inside a single `skills text` column when you need to query and index individual skills violates which normal form?

- A. 1NF
- B. 2NF
- C. 3NF
- D. BCNF

**Q2.** *(Multiple choice (one answer))* In `order_items (order_id, product_id, qty, product_name)`, which normal form is violated by storing `product_name` here?

- A. 1NF
- B. 2NF
- C. 3NF
- D. None — it is fully normalized

**Q3.** *(True or false)* Copying `unit_price_cents` from `products` into `order_items` at purchase time is an error because it duplicates the price.

- True
- False

**Q4.** *(Fill in the blank)* To enforce `UNIQUE (email)` only for active rows (`deleted_at IS NULL`), create a ______ unique index.

**Q5.** *(Find the bug)* Why does storing `dept_name` inside `employees (emp_id, name, dept_id, dept_name)` violate 3NF?

**Q6.** *(Multiple choice (one answer))* Which PostgreSQL feature automatically maintains `line_total = qty * price` on disk without writing a trigger?

- A. MATERIALIZED VIEW
- B. CHECK constraint
- C. STORED generated column
- D. UNIQUE index

**Q7.** *(Short answer)* When is `jsonb` appropriate vs relational columns in PostgreSQL?

---

## Answer key

Try every question before reading this part.

**Q1.** A (1NF)  
1NF requires atomic column values rather than multi-valued lists packed into one field.

**Q2.** B (2NF)  
`product_name` depends only on `product_id` (part of the composite primary key), violating 2NF.

**Q3.** False  
Historical purchase price is a property of the order line at that moment in time and must NOT change when catalog prices change later.

**Q4.** partial  
`CREATE UNIQUE INDEX ... ON tbl (email) WHERE deleted_at IS NULL` is a partial unique index.

**Q5.** `dept_name` depends transitively on `dept_id` rather than directly on `emp_id`, causing update anomalies when a department is renamed.  
Move `dept_name` into a `departments (dept_id, dept_name)` table.

**Q6.** C (STORED generated column)  
`GENERATED ALWAYS AS (qty * price) STORED` updates automatically on insert/update.

**Q7.** Use typed relational columns and foreign keys for core entities, relationships, and constrained fields; reserve `jsonb` for sparse, varying per-item attributes or external webhook payloads.  
Relational columns enforce constraints and join efficiently.
