from h import C, L, M, Q, S, links

L1 = L("Tasks, `async`/`await` and Concurrency (`WhenAll` / `WhenAny`)", 55, r"""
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
""", code=[
    C("Sequential vs Task.WhenAll concurrent execution and Task.WhenAny", r"""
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
""", output=r"""
WhenAll results: UserProfile:OK | Permissions:OK | BillingPlan:OK
First completed mirror: Mirror-Fast:OK
""", explain=r"""
- Starting `userTask`, `permsTask`, and `billingTask` before `await Task.WhenAll(...)` runs all three delays concurrently and preserves input order in `results`.
- `Task.WhenAny` returns the first completed `Task<string>`; awaiting `winner` unwraps either its value or any exception cleanly.
"""),
], links=links("async"))

L2 = L("`CancellationToken`, Timeouts and Async Streams (`IAsyncEnumerable<T>`)", 55, r"""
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
""", code=[
    C("CancellationToken timeout and IAsyncEnumerable streaming", r"""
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
""", output=r"""
Received: Page-1
Received: Page-2
Stream cancelled cleanly after 2 items.
""", explain=r"""
- When the consumer calls `cts.Cancel()` after `Page-2`, the next `Task.Delay(15, ct)` throws `OperationCanceledException` immediately instead of fetching pages 3-5.
"""),
], links=links("async", "cancel"))

PRACTICE = L("Practice: Parallel Throttling & Robust Async Error Handling", 45, r"""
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
""", code=[
    C("Bounded async concurrency and collecting all WhenAll exceptions", r"""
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
""", output=r"""
Completed sorted: 1, 2, 3, 4, 5
Failures: Auth unreachable | Ledger unreachable
""", explain=r"""
- `Parallel.ForEachAsync` limits concurrent tasks cleanly with `MaxDegreeOfParallelism = 2`.
- Catching around `await all` while reading `all.Exception!.InnerExceptions` captures both `"Auth unreachable"` and `"Ledger unreachable"`, whereas `catch (Exception ex)` alone would only show the first one!
"""),
], links=links("async", "cancel"))

QUIZ = L("Module 16 Assessment: Asynchronous Programming", 25, r"""
## Learning objectives

Assess your mastery of `Task`, `Task<T>`, `async`/`await`, `Task.WhenAll`, cancellation tokens, and async streams.

## Instructions

Reason through concurrency order, deadlock traps, and exception aggregation before opening the Answer Key.
""", quiz=[
    Q("mcq", "Why should `async void` be avoided except for top-level event handlers?", 1,
      "Callers cannot `await` an `async void` method, and any unhandled exception escapes the caller's `try/catch` and crashes the process.",
      options=["It compiles slowly", "Callers cannot await it and unhandled exceptions crash the process", "It always allocates a new OS thread", "It disables CancellationToken"]),
    Q("truefalse", "Awaiting tasks one by one inside a `foreach` loop runs them sequentially rather than concurrently.", True,
      "Each loop iteration pauses until its `Task` completes before starting the next one; collect tasks into a list or use `Task.WhenAll` / `Parallel.ForEachAsync` for concurrency."),
    Q("short", "When `await Task.WhenAll(t1, t2)` fails because BOTH `t1` and `t2` threw exceptions, how do you inspect ALL exceptions instead of only the first?",
      "Keep a reference `Task all = Task.WhenAll(t1, t2);`, catch around `await all;`, and read `all.Exception.InnerExceptions`.",
      "Standard `catch (Exception ex)` only surfaces the first exception thrown."),
    Q("mcq", "Which return type combines `async`/`await` with lazy `yield return` streaming?", 2,
      "`IAsyncEnumerable<T>` allows `yield return` alongside `await` and is consumed with `await foreach`.",
      options=["Task<IEnumerable<T>>", "ValueTask<List<T>>", "IAsyncEnumerable<T>", "BlockingCollection<T>"]),
    Q("debug", "An ASP.NET endpoint accepts `CancellationToken ct`, starts a loop of 10 `HttpClient` calls, and never passes `ct`. What bug occurs?",
      "If the client disconnects or the request times out, all 10 external calls keep executing instead of stopping early on cancellation.",
      "Always forward `ct` down to every async I/O call and check `ct.ThrowIfCancellationRequested()` inside loops."),
])

ASSIGN = L("Assignment: Resilient Concurrent Batch Fetcher", 55, r"""
## Learning objectives

- combine bounded async concurrency (`SemaphoreSlim` or `Parallel.ForEachAsync`), `CancellationTokenSource` deadlines, and clean result aggregation,
- handle partial failures gracefully per item without crashing the entire batch,
- stream or summarize completed jobs deterministically.

## Design notes and edge cases

Build an async batch job processor that handles 5 endpoint IDs (`"A"`, `"B"`, `"FAIL"`, `"C"`, `"SLOW"`):
1. Simulate latency asynchronously (`await Task.Delay(...)`) where `"FAIL"` throws `HttpRequestException` and `"SLOW"` takes `250ms` while normal endpoints take `15ms`.
2. Wrap each item in a per-item timeout of `80ms` (`CancellationTokenSource.CreateLinkedTokenSource(outerCt)`) + `CancelAfter(80)` so `"SLOW"` times out gracefully without blocking fast endpoints or cancelling sibling tasks in the batch.
3. Distinguish per-item timeouts cleanly from outer batch cancellation using `catch (OperationCanceledException) when (!outerCt.IsCancellationRequested)` so parent shutdown signals propagate cleanly while individual slow calls downgrade to structured error records.
4. Run the batch concurrently using `Task.WhenAll`, returning a typed `FetchOutcome(string Endpoint, bool Ok, string Detail)` per endpoint in deterministic input order rather than mutating shared collections.
""", assignment={
    "title": "Resilient concurrent batch fetcher",
    "brief": "Fetch multiple simulated endpoints concurrently with `Task.WhenAll`, per-item linked `CancellationTokenSource` timeouts, and per-item exception capture.",
    "requirements": [
        "Use `Task.WhenAll` so all 5 endpoints execute concurrently rather than sequentially.",
        "Attach a per-item 80ms timeout using `CancellationTokenSource.CreateLinkedTokenSource` so `" + '"SLOW"' + "` times out cleanly.",
        "Catch per-item `OperationCanceledException` and `Exception` so `" + '"FAIL"' + "` and `" + '"SLOW"' + "` return structured failure outcomes while `" + '"A"' + "`, `" + '"B"' + "`, `" + '"C"' + "` succeed.",
        "Print outcomes in deterministic sorted/input order.",
    ],
    "rubric": [("Concurrent Task.WhenAll fan-out", 25), ("Linked CancellationTokenSource timeout", 30),
               ("Graceful per-item error capture", 25), ("Deterministic summary output", 10),
               ("Clean disposal & zero warnings", 10)],
    "hints": ["Create `using var linked = CancellationTokenSource.CreateLinkedTokenSource(outerCt); linked.CancelAfter(80);` inside each item helper."],
    "solution": C("Concurrent batch fetcher with linked timeout cancellation", r"""
string[] endpoints = ["A", "B", "FAIL", "C", "SLOW"];
using var batchCts = new CancellationTokenSource(TimeSpan.FromSeconds(5));

var outcomes = await Task.WhenAll(endpoints.Select(ep => SafeFetchAsync(ep, batchCts.Token)));
foreach (var o in outcomes)
    Console.WriteLine($"{o.Endpoint,-5} ok={o.Ok,-5} detail={o.Detail}");

static async Task<FetchOutcome> SafeFetchAsync(string endpoint, CancellationToken outerCt)
{
    using var itemCts = CancellationTokenSource.CreateLinkedTokenSource(outerCt);
    itemCts.CancelAfter(80);
    try
    {
        int delay = endpoint == "SLOW" ? 250 : 15;
        await Task.Delay(delay, itemCts.Token);
        if (endpoint == "FAIL")
            throw new HttpRequestException("503 Service Unavailable");
        return new FetchOutcome(endpoint, true, "200 OK");
    }
    catch (OperationCanceledException) when (!outerCt.IsCancellationRequested)
    {
        return new FetchOutcome(endpoint, false, "Timeout (>80ms)");
    }
    catch (Exception ex)
    {
        return new FetchOutcome(endpoint, false, ex.Message);
    }
}

public sealed record FetchOutcome(string Endpoint, bool Ok, string Detail);
""", output=r"""
A     ok=True  detail=200 OK
B     ok=True  detail=200 OK
FAIL  ok=False detail=503 Service Unavailable
C     ok=True  detail=200 OK
SLOW  ok=False detail=Timeout (>80ms)
""", explain=r"""
- `CreateLinkedTokenSource(outerCt)` links batch-wide shutdown with each endpoint's `80ms` deadline.
- The `when (!outerCt.IsCancellationRequested)` filter distinguishes a local per-item timeout from whole-batch cancellation!
"""),
})

MODULE = M("Asynchronous Programming with async/await", "Task, Task<T>, Task.WhenAll/WhenAny, CancellationToken, Parallel.ForEachAsync and IAsyncEnumerable<T>.", [
    S("Concepts", "Async state machines, concurrency and cancellation.", [L1, L2]),
    S("Practice", "Throttling and Task.WhenAll multi-exception handling.", [PRACTICE]),
    S("Assessment", "Quiz and assignment for module 16.", [QUIZ, ASSIGN]),
])
