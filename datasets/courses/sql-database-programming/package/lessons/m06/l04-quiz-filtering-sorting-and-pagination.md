## Learning objectives

- test your understanding of `WHERE` precedence, three-valued logic, `ILIKE`, `COALESCE`, `ORDER BY NULLS`, and keyset pagination.

Answer every question before checking the answer key below.

## Questions

**Q1.** *(Multiple choice (one answer))* Which operator binds tighter in SQL `WHERE` clauses: `AND` or `OR`?

- A. AND binds tighter than OR
- B. OR binds tighter than AND
- C. They have equal precedence left-to-right
- D. Parentheses are forbidden in WHERE

**Q2.** *(Predict the output)* How many rows does `SELECT * FROM t WHERE x NOT IN (1, NULL);` return if `t` has rows `(2)` and `(3)`?

```sql
-- t contains (1), (2), (3)
```

**Q3.** *(True or false)* `NULL IS DISTINCT FROM 'active'` evaluates to `TRUE` in PostgreSQL.

- True
- False

**Q4.** *(Fill in the blank)* To match text case-insensitively in PostgreSQL using `%` and `_` wildcards, replace `LIKE` with `______`.

**Q5.** *(Multiple choice (one answer))* Where does PostgreSQL place `NULL` values by default when sorting `ORDER BY price DESC`?

- A. First (before non-null values)
- B. Last (after non-null values)
- C. Omitted automatically
- D. Causes an error

**Q6.** *(Find the bug)* Why does `SELECT * FROM orders LIMIT 10 OFFSET 50;` sometimes skip or repeat rows if there is no unique column in `ORDER BY`?

**Q7.** *(Short answer)* Why is keyset pagination preferred over large `OFFSET` values on multi-million-row tables?

---

## Answer key

Try every question before reading this part.

**Q1.** A (AND binds tighter than OR)  
`AND` has higher precedence than `OR`, so `A OR B AND C` means `A OR (B AND C)`.

**Q2.** 0 rows  
`x NOT IN (1, NULL)` means `x <> 1 AND x <> NULL`, which evaluates to `UNKNOWN` for every row, returning 0 rows!

**Q3.** True  
`IS DISTINCT FROM` treats `NULL` as a comparable state rather than returning `UNKNOWN`.

**Q4.** ILIKE  
`ILIKE` is PostgreSQL's case-insensitive pattern matching operator.

**Q5.** A (First (before non-null values))  
In PostgreSQL, `DESC` puts `NULLS FIRST` by default and `ASC` puts `NULLS LAST`; add `NULLS LAST` explicitly when ranking high-to-low.

**Q6.** Without a unique tie-breaker in `ORDER BY`, tied rows can be returned in arbitrary order across separate page queries.  
Always end `ORDER BY` with a unique column such as `order_id`.

**Q7.** Large `OFFSET` forces the database to scan and discard all skipped rows, whereas keyset pagination seeks directly to the cursor position using an index.  
Keyset pagination stays $O(\log N)$ regardless of page depth.
