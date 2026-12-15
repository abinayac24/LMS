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

## Assignment: Resilient concurrent batch fetcher

Fetch multiple simulated endpoints concurrently with `Task.WhenAll`, per-item linked `CancellationTokenSource` timeouts, and per-item exception capture.

### Requirements

1. Use `Task.WhenAll` so all 5 endpoints execute concurrently rather than sequentially.
2. Attach a per-item 80ms timeout using `CancellationTokenSource.CreateLinkedTokenSource` so `"SLOW"` times out cleanly.
3. Catch per-item `OperationCanceledException` and `Exception` so `"FAIL"` and `"SLOW"` return structured failure outcomes while `"A"`, `"B"`, `"C"` succeed.
4. Print outcomes in deterministic sorted/input order.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Concurrent Task.WhenAll fan-out | 25 |
| Linked CancellationTokenSource timeout | 30 |
| Graceful per-item error capture | 25 |
| Deterministic summary output | 10 |
| Clean disposal & zero warnings | 10 |

### Hints

- Create `using var linked = CancellationTokenSource.CreateLinkedTokenSource(outerCt); linked.CancelAfter(80);` inside each item helper.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Concurrent batch fetcher with linked timeout cancellation

```csharp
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
```

Expected output:

```text
A     ok=True  detail=200 OK
B     ok=True  detail=200 OK
FAIL  ok=False detail=503 Service Unavailable
C     ok=True  detail=200 OK
SLOW  ok=False detail=Timeout (>80ms)
```

- `CreateLinkedTokenSource(outerCt)` links batch-wide shutdown with each endpoint's `80ms` deadline.
- The `when (!outerCt.IsCancellationRequested)` filter distinguishes a local per-item timeout from whole-batch cancellation!
