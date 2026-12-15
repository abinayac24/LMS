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
