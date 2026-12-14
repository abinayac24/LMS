## Learning objectives

- test your understanding of `WITH`, `WITH RECURSIVE`, `PARTITION BY`, `ROW_NUMBER`/`RANK`/`DENSE_RANK`, `LAG`, and window frames.

Answer every question before checking the answer key below.

## Questions

**Q1.** *(Multiple choice (one answer))* If two rows tie for 1st place in `ORDER BY score DESC`, what rank does the 3rd row receive from `DENSE_RANK()` vs `RANK()`?

- A. DENSE_RANK gives 3; RANK gives 2
- B. DENSE_RANK gives 2; RANK gives 3
- C. Both give 2
- D. Both give 3

**Q2.** *(Multiple choice (one answer))* Where must you filter on the result of `ROW_NUMBER() OVER (...)`?

- A. Directly inside WHERE
- B. Inside HAVING
- C. In an outer query wrapping a CTE or subquery
- D. Inside PARTITION BY

**Q3.** *(True or false)* A window function collapses multiple rows sharing a `PARTITION BY` value into one summary row just like `GROUP BY`.

- True
- False

**Q4.** *(Fill in the blank)* To traverse a parent-child tree of arbitrary depth in SQL, start your CTE with `WITH ______ tree AS (...)`.

**Q5.** *(Find the bug)* Why does `SUM(amt) OVER (ORDER BY day)` produce unexpected identical totals on rows sharing the same `day`?

**Q6.** *(Multiple choice (one answer))* Which window function reads a column value from the *previous* row in the partition without a self-join?

- A. LAG
- B. LEAD
- C. FIRST_VALUE
- D. NTILE

**Q7.** *(Short answer)* How do you prevent infinite loops in `WITH RECURSIVE` when source data might contain an accidental parent-child cycle?

---

## Answer key

Try every question before reading this part.

**Q1.** B (DENSE_RANK gives 2; RANK gives 3)  
`DENSE_RANK()` assigns `1, 1, 2` (no gaps), whereas `RANK()` skips `2` and assigns `1, 1, 3`.

**Q2.** C (In an outer query wrapping a CTE or subquery)  
Window functions run after `WHERE`, so compute the window inside a CTE or subquery and filter in the outer `WHERE`.

**Q3.** False  
Window functions preserve every input row while computing over its partition window.

**Q4.** RECURSIVE  
`WITH RECURSIVE` combines an anchor query with a self-referencing `UNION ALL` recursive step.

**Q5.** The default frame with `ORDER BY` is `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`, which groups peer ties together; add `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`.  
Specify `ROWS` explicitly for strict row-by-row running totals.

**Q6.** A (LAG)  
`LAG(col, 1)` accesses the preceding row, while `LEAD(col, 1)` accesses the following row.

**Q7.** Track visited IDs in a path array (`WHERE NOT (id = ANY(path))`) and/or enforce a maximum depth guard (`WHERE depth < 100`).  
Cycle detection ensures recursive queries always terminate safely.
