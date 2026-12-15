## Learning objectives

Demonstrate mastery across the entire C# and .NET 8 curriculum: types and memory semantics, OOP and generics, LINQ execution, asynchronous programming, resource safety, and ASP.NET/EF Core architecture.

## Instructions

Complete all ten questions before consulting the detailed Answer Key. Score 8/10 or higher before treating yourself as production-ready for C# backend engineering roles.

## Questions

**Q1.** *(Multiple choice (one answer))* Which numeric type MUST be used for financial balances and currency calculations in C#?

- A. double
- B. float
- C. decimal
- D. nint

**Q2.** *(True or false)* A `record` class in C# provides value-based `Equals` comparison and non-destructive `with` mutation out of the box.

- True
- False

**Q3.** *(Multiple choice (one answer))* Which interface lets you safely check `if (x.CompareTo(y) > 0)` in a generic method `Max<T>(T a, T b)`?

- A. where T : class
- B. where T : IComparable<T>
- C. where T : new()
- D. where T : IDisposable

**Q4.** *(Short answer)* Explain why capturing a `for (int i = 0; i < 3; i++)` variable inside a lambda behaves differently from capturing a `foreach` loop variable in modern C#.

**Q5.** *(Multiple choice (one answer))* When consuming a deferred LINQ query multiple times (e.g., `.Any()`, `.Count()`, then `foreach`), what should you do to avoid re-executing the pipeline?

- A. Materialize once with .ToList()
- B. Wrap it in async/await
- C. Replace IEnumerable with object[]
- D. Add ConfigureAwait(false)

**Q6.** *(Find the bug)* A background helper launches `StreamWriter` without `using`, throws an early exception inside a helper, and leaves the log file locked on Windows. What is the fix?

**Q7.** *(True or false)* Calling `.AsNoTracking()` on a read-only EF Core `IQueryable<T>` speeds up queries and reduces allocations because EF Core skips snapshot change tracking.

- True
- False

**Q8.** *(Multiple choice (one answer))* In ASP.NET Core dependency injection, which mistake triggers a captive dependency error at runtime?

- A. Injecting Singleton into Scoped
- B. Injecting Transient into Scoped
- C. Injecting Singleton into Transient
- D. Injecting Scoped into Singleton

**Q9.** *(Short answer)* How do you enforce a cooperative timeout on an asynchronous `HttpClient` or `Task.Delay` call without blocking any thread?

**Q10.** *(Predict the output)* What does `Task.WhenAll(t1, t2)` do if `t1` succeeds and `t2` throws, vs if BOTH `t1` and `t2` throw?

---

## Answer key

Try every question before reading this part.

**Q1.** C (decimal)  
`decimal` uses base-10 floating point, avoiding binary rounding drift like `0.1 + 0.2 != 0.3` present in `float` and `double`.

**Q2.** True  
Unlike regular `class` types (which compare object references by default), `record` generates value equality across all public properties and supports `copy = orig with { ... }`.

**Q3.** B (where T : IComparable<T>)  
`where T : IComparable<T>` guarantees `T` implements typed `CompareTo(T? other)` cleanly without boxing.

**Q4.** C# shares one variable storage slot across all iterations of a `for` loop, whereas `foreach` creates a fresh scoped variable on every iteration (since C# 5).  
In a `for` loop, copy `int k = i;` inside the block before capturing `k`.

**Q5.** A (Materialize once with .ToList())  
Materializing once with `.ToList()` or `.ToArray()` caches the sequence elements in memory and freezes a consistent snapshot.

**Q6.** Declare `using var writer = new StreamWriter(...)` so `.Dispose()` runs deterministically even when exceptions unwind the stack.  
`using` lowers directly to a `try { ... } finally { writer?.Dispose(); }` block.

**Q7.** True  
Always use `.AsNoTracking()` for read-only endpoints that only return DTOs without calling `SaveChangesAsync()`.

**Q8.** D (Injecting Scoped into Singleton)  
Injecting a short-lived `Scoped` service (like EF Core `DbContext`) into a process-wide `Singleton` traps the scoped instance for the lifetime of the application.

**Q9.** Create `using var cts = new CancellationTokenSource(timeout)` and pass `cts.Token` to the async API, catching `OperationCanceledException`.  
Never block with `.Wait(timeout)` + `.Result` on async tasks.

**Q10.** `await Task.WhenAll(...)` waits for all tasks to finish, rethrowing `t2`'s exception in the first case; if multiple fail, `await` rethrows only the first unless you read `allTask.Exception.InnerExceptions`.  
Store `Task allTask = Task.WhenAll(...)` before awaiting if you want every inner exception.
