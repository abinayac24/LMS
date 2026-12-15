## Learning objectives

By the end of this lesson you will be able to:

- propagate `CancellationToken` parameters cleanly across asynchronous call chains and timeouts (`CancelAfter`),
- catch `OperationCanceledException` to shut down work gracefully when a caller disconnects or a deadline expires,
- produce and consume paginated or streaming asynchronous results with `IAsyncEnumerable<T>` and `await foreach`.

## Cooperative cancellation with `CancellationToken`

In .NET, you never forcibly abort a thread from outside because that corrupts shared memory and leaves locks orphaned. Instead, asynchronous operations accept a **`CancellationToken`** by convention as their last parameter (often defaulting to `CancellationToken ct = default`).

A caller creates a **`using var cts = new CancellationTokenSource(TimeSpan.FromMilliseconds(...))`**, passes `cts.Token` down the call stack, and every `Task.Delay(..., ct)`, `HttpClient.GetAsync(..., ct)`, or EF Core `ToListAsync(ct)` monitors `ct`. On cancellation, the operation stops immediately and throws **`OperationCanceledException`** (or its subclass `TaskCanceledException`).

## Streaming rows asynchronously with `IAsyncEnumerable<T>`

Returning `Task<List<T>>` forces a server to buffer every page in memory before the caller receives item #1. Combining `async` with `yield return` creates an **`IAsyncEnumerable<T>`** consumed with **`await foreach`**, yielding batches as each page arrives over the network. Add `[EnumeratorCancellation] CancellationToken ct = default` on the generator parameter so `.WithCancellation(token)` propagates directly to inner awaits!

## Real-world application and common mistakes

ASP.NET Core automatically passes `HttpContext.RequestAborted` into controller and Minimal API endpoints so aborted browser requests stop running expensive SQL queries immediately instead of wasting server CPU.

Common mistakes include:
- Swallowing `OperationCanceledException` inside a broad `catch (Exception)` without checking `when (!ct.IsCancellationRequested)` or rethrowing cancellation.
- Ignoring `CancellationToken` inside CPU/I/O loops instead of calling `ct.ThrowIfCancellationRequested()`.
- Forgetting `await Task.WhenAll` error handling nuance: `await` only rethrows the first exception unless you inspect `task.Exception?.InnerExceptions`.

#### Example: CancellationToken timeout and IAsyncEnumerable streaming

```csharp
using System.Runtime.CompilerServices;

using var cts = new CancellationTokenSource();
int count = 0;

try
{
    await foreach (var item in StreamPagesAsync(cts.Token))
    {
        Console.WriteLine($"Received: {item}");
        count++;
        if (count == 2) cts.Cancel(); // consumer stops early after 2 items
    }
}
catch (OperationCanceledException)
{
    Console.WriteLine($"Stream cancelled cleanly after {count} items.");
}

static async IAsyncEnumerable<string> StreamPagesAsync(
    [EnumeratorCancellation] CancellationToken ct = default)
{
    for (int page = 1; page <= 5; page++)
    {
        ct.ThrowIfCancellationRequested();
        await Task.Delay(15, ct);
        yield return $"Page-{page}";
    }
}
```

Expected output:

```text
Received: Page-1
Received: Page-2
Stream cancelled cleanly after 2 items.
```

- When the consumer calls `cts.Cancel()` after `Page-2`, the next `Task.Delay(15, ct)` throws `OperationCanceledException` immediately instead of fetching pages 3-5.
