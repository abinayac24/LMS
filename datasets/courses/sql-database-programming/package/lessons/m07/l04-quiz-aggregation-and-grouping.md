## Learning objectives

- test your understanding of `COUNT(*)`, `COUNT(col)`, `NULL` handling in aggregates, `GROUP BY`, `HAVING`, `FILTER`, and `ROLLUP`.

Answer every question before checking the answer key below.

## Questions

**Q1.** *(Predict the output)* Given column `bonus` with values `(100, NULL, 200)`, what does `SELECT COUNT(*), COUNT(bonus), AVG(bonus) FROM t;` return?

```sql
-- rows: (100), (NULL), (200)
```

**Q2.** *(Multiple choice (one answer))* In what order are clauses evaluated conceptually in a grouped query?

- A. SELECT -> WHERE -> GROUP BY -> HAVING
- B. WHERE -> GROUP BY -> HAVING -> ORDER BY
- C. HAVING -> WHERE -> GROUP BY -> ORDER BY
- D. GROUP BY -> WHERE -> ORDER BY -> HAVING

**Q3.** *(True or false)* If zero rows match a `WHERE` filter, `SELECT SUM(amount) FROM orders WHERE 1=0;` returns `0`.

- True
- False

**Q4.** *(Fill in the blank)* Which PostgreSQL clause lets you attach a row condition directly to a single aggregate like `COUNT(*) ______ (WHERE paid)`?

**Q5.** *(Find the bug)* Why does `SELECT dept, salary FROM emp GROUP BY dept;` fail to compile in PostgreSQL?

**Q6.** *(Multiple choice (one answer))* What does `GROUP BY ROLLUP (a, b)` produce?

- A. Only (a, b) groups
- B. All 4 combinations including (NULL, b)
- C. (a, b), (a) subtotals, and grand total ()
- D. Sorted rows only

**Q7.** *(Short answer)* When should a condition be written in `WHERE` instead of `HAVING`?

**Q8.** *(Multiple choice (one answer))* What does `STRING_AGG(tag, ', ' ORDER BY tag)` guarantee that `STRING_AGG(tag, ', ')` does NOT?

- A. Deterministic sorted order of the joined values
- B. Deduplication of tags
- C. Conversion of NULLs to empty strings
- D. Faster index usage

---

## Answer key

Try every question before reading this part.

**Q1.** 3, 2, 150  
`COUNT(*)` counts all 3 rows; `COUNT(bonus)` ignores `NULL` (2); `AVG(bonus)` averages `(100 + 200) / 2 = 150`.

**Q2.** B (WHERE -> GROUP BY -> HAVING -> ORDER BY)  
Row filtering (`WHERE`) runs first, then `GROUP BY`, then group filtering (`HAVING`), then `ORDER BY`.

**Q3.** False  
`SUM` over zero rows returns `NULL` (while `COUNT(*)` returns `0`); wrap with `COALESCE(SUM(amount), 0)`.

**Q4.** FILTER  
`FILTER (WHERE ...)` computes conditional aggregates cleanly without `CASE WHEN`.

**Q5.** `salary` is neither in `GROUP BY` nor wrapped in an aggregate function (`AVG(salary)`, `MAX(salary)`, etc.).  
Every selected non-grouped column must be aggregated.

**Q6.** C ((a, b), (a) subtotals, and grand total ())  
`ROLLUP (a, b)` produces `(a, b)`, `(a, NULL)` subtotals, and `(NULL, NULL)` grand total.

**Q7.** Whenever it tests individual row columns rather than aggregate results, because `WHERE` filters rows early before grouping work begins.  
Reserve `HAVING` strictly for post-aggregation conditions.

**Q8.** A (Deterministic sorted order of the joined values)  
Adding `ORDER BY` inside the aggregate ensures the concatenated tags always appear in deterministic sorted order.
