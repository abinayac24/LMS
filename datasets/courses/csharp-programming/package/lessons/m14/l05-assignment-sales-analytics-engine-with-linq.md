## Learning objectives

- combine `Where`, `SelectMany`, `GroupBy`, `Join`, `OrderByDescending`, and `MaxBy` in a clean reporting pipeline,
- materialize results intentionally so repeated summary queries do not re-enumerate underlying iterators,
- handle empty or missing categories safely without crashing.

## Design notes and edge cases

Given lists of `Region(int Id, string Name)` and `Sale(int RegionId, string Sku, string Category, int Units, decimal UnitPrice, bool Refunded)`, write a LINQ analytics report that:
1. Excludes refunded sales (`!s.Refunded`).
2. Joins valid sales with `Region` names.
3. Prints total revenue per region (sorted descending by revenue).
4. Prints category totals (`Category`, total units sold, total revenue) and identifies the top-revenue category using `MaxBy`.
5. Computes total revenue of a missing category `"Hardware"` safely as `0.00` without throwing.

Materialize the filtered, joined projection once with `.ToList()` before running multiple independent groupings so the underlying join does not repeat on every report pass.

## Assignment: Sales analytics engine with LINQ

Analyze non-refunded sales across regions and categories using LINQ `Where`, `Join`, `GroupBy`, `OrderByDescending`, `MaxBy`, and `DefaultIfEmpty`.

### Requirements

1. Filter out refunded transactions before joining or aggregating.
2. Join sales with regions on `RegionId` and rank regions by revenue descending.
3. Aggregate category revenue and units sold, then find the top category with `MaxBy`.
4. Safely compute the average unit price for an empty category query using `DefaultIfEmpty(0m)`.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Filtering & Join correctness | 25 |
| GroupBy & revenue ranking | 25 |
| MaxBy & safe empty-sequence handling | 20 |
| Materialization & clarity | 20 |
| Clean output & zero warnings | 10 |

### Hints

- Materialize valid joined sales with `.ToList()` once before deriving regional and category reports.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: LINQ sales analytics reference solution

```csharp
var regions = new[] { new Region(1, "West"), new Region(2, "East"), new Region(3, "Central") };
var sales = new[]
{
    new Sale(1, "KB-1", "Peripherals", 4, 75m, false),
    new Sale(2, "MN-9", "Displays", 2, 300m, false),
    new Sale(1, "MN-9", "Displays", 1, 300m, true),   // refunded: ignore
    new Sale(2, "KB-1", "Peripherals", 6, 75m, false),
    new Sale(3, "DK-2", "Docks", 3, 120m, false),
};

var validJoined = sales
    .Where(s => !s.Refunded)
    .Join(regions, s => s.RegionId, r => r.Id, (s, r) => new
    {
        Region = r.Name,
        s.Category,
        s.Units,
        s.UnitPrice,
        Revenue = s.Units * s.UnitPrice
    })
    .ToList();

Console.WriteLine("=== Region Revenue ===");
foreach (var r in validJoined.GroupBy(x => x.Region)
    .Select(g => new { Region = g.Key, Revenue = g.Sum(x => x.Revenue) })
    .OrderByDescending(x => x.Revenue))
{
    Console.WriteLine($"{r.Region}: ${r.Revenue:F2}");
}

var categoryReport = validJoined
    .GroupBy(x => x.Category)
    .Select(g => new { Category = g.Key, Units = g.Sum(x => x.Units), Revenue = g.Sum(x => x.Revenue) })
    .OrderByDescending(x => x.Revenue)
    .ToList();

Console.WriteLine("=== Category Summary ===");
foreach (var c in categoryReport)
    Console.WriteLine($"{c.Category}: {c.Units} units, ${c.Revenue:F2}");

var top = categoryReport.MaxBy(c => c.Revenue);
Console.WriteLine($"Top Category: {top?.Category} (${top?.Revenue:F2})");

decimal hardwareAvg = validJoined
    .Where(x => x.Category == "Hardware")
    .Select(x => x.UnitPrice)
    .DefaultIfEmpty(0m)
    .Average();
Console.WriteLine($"Hardware Avg Price: ${hardwareAvg:F2}");

public sealed record Region(int Id, string Name);
public sealed record Sale(int RegionId, string Sku, string Category, int Units, decimal UnitPrice, bool Refunded);
```

Expected output:

```text
=== Region Revenue ===
East: $1050.00
Central: $360.00
West: $300.00
=== Category Summary ===
Peripherals: 10 units, $750.00
Displays: 2 units, $600.00
Docks: 3 units, $360.00
Top Category: Peripherals ($750.00)
Hardware Avg Price: $0.00
```

- Materializing `validJoined` once prevents repeating the `Where` + `Join` pass across three separate summaries.
- Refunded sale (`$300.00` in West) is excluded cleanly, and missing category `"Hardware"` averages safely to `$0.00`.
