## Learning objectives

Assess your mastery of `Task`, `Task<T>`, `async`/`await`, `Task.WhenAll`, cancellation tokens, and async streams.

## Instructions

Reason through concurrency order, deadlock traps, and exception aggregation before opening the Answer Key.

## Questions

**Q1.** *(Multiple choice (one answer))* Why should `async void` be avoided except for top-level event handlers?

- A. It compiles slowly
- B. Callers cannot await it and unhandled exceptions crash the process
- C. It always allocates a new OS thread
- D. It disables CancellationToken

**Q2.** *(True or false)* Awaiting tasks one by one inside a `foreach` loop runs them sequentially rather than concurrently.

- True
- False

**Q3.** *(Short answer)* When `await Task.WhenAll(t1, t2)` fails because BOTH `t1` and `t2` threw exceptions, how do you inspect ALL exceptions instead of only the first?

**Q4.** *(Multiple choice (one answer))* Which return type combines `async`/`await` with lazy `yield return` streaming?

- A. Task<IEnumerable<T>>
- B. ValueTask<List<T>>
- C. IAsyncEnumerable<T>
- D. BlockingCollection<T>

**Q5.** *(Find the bug)* An ASP.NET endpoint accepts `CancellationToken ct`, starts a loop of 10 `HttpClient` calls, and never passes `ct`. What bug occurs?

---

## Answer key

Try every question before reading this part.

**Q1.** B (Callers cannot await it and unhandled exceptions crash the process)  
Callers cannot `await` an `async void` method, and any unhandled exception escapes the caller's `try/catch` and crashes the process.

**Q2.** True  
Each loop iteration pauses until its `Task` completes before starting the next one; collect tasks into a list or use `Task.WhenAll` / `Parallel.ForEachAsync` for concurrency.

**Q3.** Keep a reference `Task all = Task.WhenAll(t1, t2);`, catch around `await all;`, and read `all.Exception.InnerExceptions`.  
Standard `catch (Exception ex)` only surfaces the first exception thrown.

**Q4.** C (IAsyncEnumerable<T>)  
`IAsyncEnumerable<T>` allows `yield return` alongside `await` and is consumed with `await foreach`.

**Q5.** If the client disconnects or the request times out, all 10 external calls keep executing instead of stopping early on cancellation.  
Always forward `ct` down to every async I/O call and check `ct.ThrowIfCancellationRequested()` inside loops.
