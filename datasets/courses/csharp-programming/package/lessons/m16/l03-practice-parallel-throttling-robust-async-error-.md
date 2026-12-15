## Learning objectives

By the end of this lesson you will be able to:

- bound concurrent asynchronous operations using `SemaphoreSlim` so external services are never overwhelmed,
- inspect all `AggregateException` inner failures when `Task.WhenAll` runs multiple failing tasks,
- combine retry/fallback logic cleanly with `CancellationToken` checks.

## Guided exercises

1. **Bounded concurrency with `Parallel.ForEachAsync` (.NET 6+)**: Process five asynchronous jobs with `MaxDegreeOfParallelism = 2` cleanly using built-in `Parallel.ForEachAsync`. Because concurrent callbacks run on worker threads out of order, record finished IDs into a thread-safe `ConcurrentBag<int>` (rather than an unsynchronized `List<int>`, which corrupts internal state under concurrent `.Add` calls!) and sort at the end for deterministic reporting.
2. **Inspecting multiple failures from `Task.WhenAll`**: Remember that `await Task.WhenAll(t1, t2, t3)` unwraps and rethrows only the *first* exception! Capture `Task all = Task.WhenAll(...);` first, wrap `await all;` in `try/catch`, and inspect `all.Exception!.InnerExceptions` to log every single failing service deterministically instead of silently hiding second and third errors.
3. **Choosing between `Parallel.ForEachAsync` and `SemaphoreSlim`**: Use `Parallel.ForEachAsync` for uniform work over a collection; use `SemaphoreSlim` when heterogeneous endpoints share one rate-limit budget across different call sites.

## Real-world application and common mistakes

Calling 500 downstream microservices simultaneously with unrestricted `Task.WhenAll` triggers HTTP 429 rate-limit throttling, database connection-pool exhaustion, and TCP socket depletion. Using `Parallel.ForEachAsync` with bounded `MaxDegreeOfParallelism` caps in-flight work cleanly while retaining full `async`/`await` non-blocking I/O, and inspecting `all.Exception.InnerExceptions` avoids masking cascading outages during incident triage.

#### Example: Bounded async concurrency and collecting all WhenAll exceptions

```csharp
using System.Collections.Concurrent;

// 1. Bounded parallelism with Parallel.ForEachAsync
var completed = new ConcurrentBag<int>();
await Parallel.ForEachAsync(
    Enumerable.Range(1, 5),
    new ParallelOptions { MaxDegreeOfParallelism = 2 },
    async (id, ct) =>
    {
        await Task.Delay(10, ct);
        completed.Add(id);
    });
Console.WriteLine("Completed sorted: " + string.Join(", ", completed.Order()));

// 2. Inspecting every failure from Task.WhenAll
Task all = Task.WhenAll(
    FailAsync("Auth", 10),
    Task.CompletedTask,
    FailAsync("Ledger", 20));
try
{
    await all;
}
catch
{
    var msgs = all.Exception!.InnerExceptions.Select(e => e.Message).Order();
    Console.WriteLine("Failures: " + string.Join(" | ", msgs));
}

static async Task FailAsync(string svc, int delayMs)
{
    await Task.Delay(delayMs);
    throw new InvalidOperationException($"{svc} unreachable");
}
```

Expected output:

```text
Completed sorted: 1, 2, 3, 4, 5
Failures: Auth unreachable | Ledger unreachable
```

- `Parallel.ForEachAsync` limits concurrent tasks cleanly with `MaxDegreeOfParallelism = 2`.
- Catching around `await all` while reading `all.Exception!.InnerExceptions` captures both `"Auth unreachable"` and `"Ledger unreachable"`, whereas `catch (Exception ex)` alone would only show the first one!
