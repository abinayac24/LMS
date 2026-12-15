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
