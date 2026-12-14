## Learning objectives

- test your understanding of `INNER`/`LEFT`/`FULL OUTER`/`CROSS` joins, self-joins, join fan-outs, and `UNION`/`INTERSECT`/`EXCEPT`.

Answer every question before checking the answer key below.

## Questions

**Q1.** *(Multiple choice (one answer))* What happens when you add `WHERE right_table.status = 'active'` to a `LEFT JOIN`?

- A. Unmatched rows still appear with NULL
- B. PostgreSQL throws a syntax error
- C. Unmatched left rows are dropped just like INNER JOIN
- D. Only NULL rows appear

**Q2.** *(Multiple choice (one answer))* Which join pattern finds rows in table A that have NO matching row in table B?

- A. CROSS JOIN B
- B. LEFT JOIN B ... WHERE B.pk IS NULL
- C. INNER JOIN B
- D. RIGHT JOIN B

**Q3.** *(True or false)* `UNION ALL` removes duplicate rows between the two queries just like `UNION`.

- True
- False

**Q4.** *(Fill in the blank)* Which set operator returns rows present in the first query that do NOT appear in the second query?

**Q5.** *(Find the bug)* Why does joining `customers -> orders` AND `customers -> tickets` in one query cause `SUM(orders.amount)` to be too high?

**Q6.** *(Multiple choice (one answer))* What is required to write a self-join on a single table `employees`?

- A. Two distinct table aliases in FROM/JOIN
- B. A materialized view
- C. A temporary copy of the table
- D. FULL OUTER JOIN

**Q7.** *(Short answer)* When is `FULL OUTER JOIN` useful in data engineering?

---

## Answer key

Try every question before reading this part.

**Q1.** C (Unmatched left rows are dropped just like INNER JOIN)  
Unmatched rows have `NULL` for `right_table.status`, which fails `= 'active'` and turns the `LEFT JOIN` into an `INNER JOIN`.

**Q2.** B (LEFT JOIN B ... WHERE B.pk IS NULL)  
An anti-join uses `LEFT JOIN B ON ... WHERE B.pk IS NULL` (or `NOT EXISTS`).

**Q3.** False  
`UNION` deduplicates rows (requiring a sort or hash), whereas `UNION ALL` keeps all rows directly and is faster.

**Q4.** EXCEPT  
`Q1 EXCEPT Q2` computes set difference.

**Q5.** If a customer has 2 orders and 3 tickets, the join creates 2 x 3 = 6 rows, counting every order 3 times (Cartesian fan-out).  
Aggregate `orders` and `tickets` in separate subqueries/CTEs before joining to `customers`.

**Q6.** A (Two distinct table aliases in FROM/JOIN)  
Give the same table two distinct aliases (such as `e` and `m`) so columns are unambiguous.

**Q7.** When reconciling two datasets (e.g., billing vs ledger) to see matched pairs plus rows missing from either side in one pass.  
Rows present only on the left or only on the right show `NULL` on the opposite side.
