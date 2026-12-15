## Learning objectives

By the end of this lesson you will be able to:

- write non-blocking asynchronous methods returning `Task` or `Task<T>` using `async` and `await`,
- run independent I/O operations concurrently with `Task.WhenAll` and `Task.WhenAny` instead of sequential `await` inside loops,
- avoid deadlocks and lost exceptions caused by `.Result`, `.Wait()`, and `async void` methods.

## Why `async`/`await` frees threads without creating new ones

When a thread blocks synchronously (`Thread.Sleep` or `HttpClient.GetStringAsync(...).Result`), that OS thread sits idle doing zero useful work while waiting for network sockets or disk drives. In a web server handling 5,000 requests/second, thread starvation exhausts the ThreadPool and spikes tail latency!

Marking a method **`async Task<T>`** turns it into a compiler-generated state machine: when execution hits `await operation`, the current thread is immediately **returned to the ThreadPool** to serve other callers. Once the underlying I/O completes, any available ThreadPool thread resumes execution right after the `await` with full exception propagation.

## Sequential `await` vs concurrent `Task.WhenAll`

A very common mistake is putting `await` inside a `foreach` loop when the calls do not depend on one another:
- **Sequential**: `await FetchUserAsync(1); await FetchOrdersAsync(1);` waits `T1 + T2`.
- **Concurrent**: Start both tasks first (`var t1 = FetchUserAsync(1); var t2 = FetchOrdersAsync(1);`), then **`await Task.WhenAll(t1, t2)`**, waiting only `max(T1, T2)`!

## Real-world application and common mistakes

Microservice aggregators, parallel database/API fan-outs, and background batch workers rely on `Task.WhenAll` (often bounded by `SemaphoreSlim` when calling external rate-limited APIs).

Common mistakes include:
- Writing **`async void`** outside top-level UI event handlers — exceptions thrown inside `async void` bypass `try/catch` and crash the entire process! Always return `Task` or `Task<T>`.
- Calling **`.Result`** or **`.Wait()`** on a `Task` ("sync-over-async"), which risks deadlocks in UI/legacy contexts and causes thread-pool starvation under load.
- Forgetting `ConfigureAwait(false)` inside reusable NuGet libraries (though modern ASP.NET Core has no `SynchronizationContext`).

#### Example: Sequential vs Task.WhenAll concurrent execution and Task.WhenAny

```csharp
// Start independent tasks concurrently, then await Task.WhenAll
var userTask = FetchAsync("UserProfile", 30);
var permsTask = FetchAsync("Permissions", 25);
var billingTask = FetchAsync("BillingPlan", 20);

string[] results = await Task.WhenAll(userTask, permsTask, billingTask);
Console.WriteLine("WhenAll results: " + string.Join(" | ", results));

// Task.WhenAny races two mirrors; deterministically slow mirror vs fast mirror
var fastMirror = FetchAsync("Mirror-Fast", 10);
var slowMirror = FetchAsync("Mirror-Slow", 120);
Task<string> winner = await Task.WhenAny(fastMirror, slowMirror);
Console.WriteLine("First completed mirror: " + await winner);

await slowMirror; // ensure remaining background task finishes cleanly

static async Task<string> FetchAsync(string name, int delayMs)
{
    await Task.Delay(delayMs);
    return $"{name}:OK";
}
```

Expected output:

```text
WhenAll results: UserProfile:OK | Permissions:OK | BillingPlan:OK
First completed mirror: Mirror-Fast:OK
```

- Starting `userTask`, `permsTask`, and `billingTask` before `await Task.WhenAll(...)` runs all three delays concurrently and preserves input order in `results`.
- `Task.WhenAny` returns the first completed `Task<string>`; awaiting `winner` unwraps either its value or any exception cleanly.
