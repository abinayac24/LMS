## Learning objectives

- Check your understanding of database fundamentals, relational concepts, installation and running scripts.

Answer every question, then compare with the answer key at the end.

## Questions

**Q1.** *(Multiple choice (one answer))* Which statement best describes a DBMS?

- A. A file format for spreadsheets
- B. Software that stores data and lets many users query and change it safely
- C. A programming language
- D. A backup tool

**Q2.** *(Multiple choice (one answer))* Which SQL sub-language does `CREATE TABLE` belong to?

- A. DML
- B. DQL
- C. DDL
- D. DCL

**Q3.** *(Multiple choice (several answers))* Which are ACID properties? (choose all that apply)

- A. Atomicity
- B. Availability
- C. Isolation
- D. Durability
- E. Distribution

**Q4.** *(True or false)* Rows of a table are always returned in the order they were inserted.

- True
- False

**Q5.** *(Multiple choice (one answer))* Students take many courses and courses have many students. How is this stored?

- A. A course_list text column in students
- B. A foreign key in courses
- C. A junction table with two foreign keys
- D. Two primary keys in one table

**Q6.** *(Fill in the blank)* To test whether a column has no value you write `phone ____ NULL`.

**Q7.** *(Predict the output)* What does this script print in the `result` column?

```sql
SELECT 2 + 3 * 4 AS result;
```

**Q8.** *(Find the bug)* Why does this statement fail, and how do you fix it?

```sql
SELECT * FROM courses WHERE title = "Databases";
```

**Q9.** *(Short answer)* What does the psql option `-v ON_ERROR_STOP=1` do, and why is it useful in scripts?

**Q10.** *(Multiple choice (one answer))* Which default port does PostgreSQL listen on?

- A. 3306
- B. 1433
- C. 5432
- D. 8080

---

## Answer key

Try every question before reading this part.

**Q1.** B (Software that stores data and lets many users query and change it safely)  
A database management system manages storage, concurrency, integrity, security and querying.

**Q2.** C (DDL)  
Data Definition Language defines objects: CREATE, ALTER, DROP.

**Q3.** A (Atomicity), C (Isolation), D (Durability)  
ACID = Atomicity, Consistency, Isolation, Durability. Availability and distribution are not part of it.

**Q4.** False  
Row order is unspecified unless you use ORDER BY.

**Q5.** C (A junction table with two foreign keys)  
A many-to-many relationship needs a junction (link) table such as enrolments(student_id, course_id).

**Q6.** IS  
Comparisons with = NULL are never true; IS NULL is the correct test.

**Q7.** 14  
Multiplication binds tighter than addition: 3 * 4 = 12, plus 2 = 14.

**Q8.** Double quotes denote an identifier, so PostgreSQL looks for a column named Databases. Use single quotes: 'Databases'.  
In SQL, single quotes delimit string literals, double quotes delimit names.

**Q9.** It makes psql stop at the first error (and exit with a non-zero status) instead of continuing with later statements.  
Continuing after an error can run later statements against a half-built database and hide the original problem.

**Q10.** C (5432)  
5432 is PostgreSQL's default; 3306 is MySQL and 1433 is SQL Server.
