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
