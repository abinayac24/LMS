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
