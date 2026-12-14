## Learning objectives

- test your understanding of `LANGUAGE sql` vs `plpgsql`, parameter shadowing, `INTO STRICT`, `CREATE PROCEDURE`, and volatility markers.

Answer every question before checking the answer key below.

## Questions

**Q1.** *(Multiple choice (one answer))* How do you invoke a PostgreSQL stored procedure created with `CREATE PROCEDURE`?

- A. SELECT proc_name()
- B. CALL proc_name()
- C. EXEC proc_name()
- D. RUN proc_name()

**Q2.** *(Multiple choice (one answer))* Which volatility category must a function declare to be used inside an expression index or generated column?

- A. IMMUTABLE
- B. STABLE
- C. VOLATILE
- D. DETERMINISTIC

**Q3.** *(True or false)* Writing `WHERE email = email` inside a PL/pgSQL function whose parameter is named `email` automatically matches the table column to the parameter.

- True
- False

**Q4.** *(Fill in the blank)* Adding the keyword `______` to `SELECT col INTO var` makes PL/pgSQL raise an error if zero rows or more than one row match.

**Q5.** *(Find the bug)* Why does marking `CREATE FUNCTION age_days(d date) ... SELECT CURRENT_DATE - d ...` as `IMMUTABLE` cause bugs?

**Q6.** *(Multiple choice (one answer))* Which built-in boolean variable becomes `FALSE` immediately after an `UPDATE` or `DELETE` affects zero rows in PL/pgSQL?

- A. ROW_COUNT
- B. SQLOK
- C. FOUND
- D. EMPTY

**Q7.** *(Short answer)* When should you prefer a plain `LANGUAGE sql` function over `LANGUAGE plpgsql`?

---

## Answer key

Try every question before reading this part.

**Q1.** B (CALL proc_name())  
Procedures are executed via `CALL proc_name(...)`, whereas functions are called inside expressions like `SELECT fn(...)`.

**Q2.** A (IMMUTABLE)  
`IMMUTABLE` promises the result depends solely on its input arguments forever.

**Q3.** False  
Unqualified names resolve to the table column first on both sides (`users.email = users.email`); always prefix parameters like `p_email`.

**Q4.** STRICT  
`SELECT ... INTO STRICT` guarantees exactly one matching row.

**Q5.** `CURRENT_DATE` changes every day; marking it `IMMUTABLE` lies to the planner/indexes. Use `STABLE` instead.  
Functions reading `now()` or `CURRENT_DATE` are `STABLE`, never `IMMUTABLE`.

**Q6.** C (FOUND)  
`FOUND` is automatically set after `SELECT INTO`, `UPDATE`, `DELETE`, and `INSERT`.

**Q7.** When the logic is a pure single query or expression with no loops or exception blocks, because PostgreSQL can inline `LANGUAGE sql` functions into the caller's execution plan.  
Inlining eliminates function-call overhead and unlocks index usage.
