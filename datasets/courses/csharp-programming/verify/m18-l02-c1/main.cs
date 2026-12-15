// Fix 1: decimal instead of double prevents penny drift
decimal subtotal = 0.10m + 0.20m;
if (subtotal != 0.30m) throw new Exception("Money precision mismatch");

// Fix 2: loop capture safe with foreach / local copy
var evaluators = new List<Func<int>>();
for (int i = 1; i <= 3; i++)
{
    int copy = i;
    evaluators.Add(() => copy * 10);
}
Console.WriteLine("Closures: " + string.Join(", ", evaluators.Select(fn => fn())));

// Fix 3: safe empty aggregation
decimal emptyAvg = Array.Empty<decimal>().DefaultIfEmpty(0m).Average();
Console.WriteLine($"Empty avg safe: {emptyAvg:F2} | Decimal exact: {subtotal:F2}");
