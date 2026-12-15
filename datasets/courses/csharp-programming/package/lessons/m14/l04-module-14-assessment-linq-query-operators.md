## Learning objectives

Verify your understanding of deferred execution, materialization, flattening, grouping, joins, and safe LINQ aggregations.

## Instructions

Answer every question from memory first before checking the detailed Answer Key. Pay particular attention to when LINQ actually executes versus when it only builds an iterator pipeline, and which operators avoid quadratic lookups or empty-sequence crashes.

## Questions

**Q1.** *(Multiple choice (one answer))* Which LINQ call executes immediately and materializes results into memory?

- A. Where(x => x > 0)
- B. Select(x => x * 2)
- C. ToList()
- D. OrderBy(x => x)

**Q2.** *(True or false)* Using `items.Any()` is generally more efficient than `items.Count() > 0` for checking whether a sequence is non-empty.

- True
- False

**Q3.** *(Short answer)* Which operator flattens an `IEnumerable<Order>` where each `Order` contains a `List<Item>` into a single `IEnumerable<Item>`?

**Q4.** *(Predict the output)* What happens if you define `var q = nums.Where(n => n > 2);`, append `5` to `nums`, and then iterate `q`?

**Q5.** *(Find the bug)* A query calls `products.Max(p => p.Price)` and returns a `decimal`, but the caller wants the `Product` object itself. How do you fix it?

**Q6.** *(Multiple choice (one answer))* What does `scores.DefaultIfEmpty(0).Average()` prevent on an empty `int[]`?

- A. NullReferenceException
- B. InvalidOperationException
- C. OverflowException
- D. KeyNotFoundException

---

## Answer key

Try every question before reading this part.

**Q1.** C (ToList())  
`ToList()` iterates the query right away and stores results in a `List<T>`, whereas `Where`, `Select`, and `OrderBy` are deferred.

**Q2.** True  
`Any()` stops after reading at most one element, whereas `Count()` may walk the entire `IEnumerable<T>`.

**Q3.** `SelectMany` flattens one-to-many child collections into a single sequence.  
Using `Select` instead would produce a nested `IEnumerable<List<Item>>`.

**Q4.** The output includes `5` because `Where` uses deferred execution and evaluates `nums` only when iterated.  
To freeze results before mutating `nums`, materialize with `.ToList()`.

**Q5.** Replace `.Max(p => p.Price)` with `.MaxBy(p => p.Price)` (available in .NET 6+).  
`Max` projects the numeric value, whereas `MaxBy` compares by the key and returns the source element.

**Q6.** B (InvalidOperationException)  
`Average()` throws `InvalidOperationException` on an empty sequence; `DefaultIfEmpty(0)` yields `[0]` so the average evaluates safely to `0`.
