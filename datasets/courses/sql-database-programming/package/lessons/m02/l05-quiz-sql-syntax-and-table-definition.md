## Learning objectives

- Check your understanding of SQL syntax, CREATE, ALTER and DROP.

## Questions

**Q1.** *(Multiple choice (one answer))* You run `CREATE TABLE Products (...)`. What name is stored?

- A. Products
- B. products
- C. PRODUCTS
- D. it depends on the operating system

**Q2.** *(Predict the output)* What is the value of `result`?

```sql
SELECT 9 / 4 AS result;
```

**Q3.** *(Fill in the blank)* Complete the literal so it reads O'Brien: `'O__Brien'`

**Q4.** *(Multiple choice (one answer))* Which definition gives a standard auto-numbered key that refuses manual values?

- A. id serial
- B. id integer GENERATED ALWAYS AS IDENTITY
- C. id integer AUTO_INCREMENT
- D. id integer DEFAULT 1

**Q5.** *(True or false)* `DROP TABLE` uses CASCADE by default.

- True
- False

**Q6.** *(Multiple choice (several answers))* Which statements change an existing table's structure? (choose all)

- A. ALTER TABLE t ADD COLUMN c text
- B. UPDATE t SET c = 1
- C. ALTER TABLE t RENAME TO u
- D. TRUNCATE t

**Q7.** *(Find the bug)* This fails with `column "email" of relation "users" contains null values`. Why, and what do you do?

```sql
ALTER TABLE users ALTER COLUMN email SET NOT NULL;
```

**Q8.** *(Short answer)* Give two differences between DELETE (without WHERE) and TRUNCATE.

**Q9.** *(Multiple choice (one answer))* What does `SET search_path = sales, public` change?

- A. The database you are connected to
- B. Where unqualified table names are looked up
- C. The owner of the schema
- D. Nothing until the server restarts

---

## Answer key

Try every question before reading this part.

**Q1.** B (products)  
Unquoted identifiers are folded to lower case in PostgreSQL.

**Q2.** 2  
Both operands are integers, so the division truncates.

**Q3.** '' (two single quotes)  
Inside a standard string, a single quote is written as two single quotes.

**Q4.** B (id integer GENERATED ALWAYS AS IDENTITY)  
GENERATED ALWAYS AS IDENTITY is the SQL-standard form; AUTO_INCREMENT is MySQL.

**Q5.** False  
The default is RESTRICT: a table with dependants is not dropped.

**Q6.** A (ALTER TABLE t ADD COLUMN c text), C (ALTER TABLE t RENAME TO u)  
UPDATE and TRUNCATE change data, not structure.

**Q7.** Some rows already have a NULL email. Fill or remove them (UPDATE/DELETE) before adding NOT NULL.  
SET NOT NULL validates every existing row.

**Q8.** TRUNCATE is much faster on large tables and does not fire row-level DELETE triggers; it can also restart identity numbering.  
Both remove all rows, but TRUNCATE discards the data files instead of deleting row by row.

**Q9.** B (Where unqualified table names are looked up)  
search_path lists the schemas searched for unqualified names, for the current session.
