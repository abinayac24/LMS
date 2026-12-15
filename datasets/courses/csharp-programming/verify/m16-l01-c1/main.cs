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
