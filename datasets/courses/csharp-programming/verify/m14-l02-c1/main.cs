var customers = new[] { new Customer(1, "Northwind"), new Customer(2, "Contoso") };
var invoices = new[]
{
    new Invoice("INV-1", 1, [new Line("Compute", 2, 50m), new Line("Storage", 1, 20m)]),
    new Invoice("INV-2", 2, [new Line("Compute", 4, 50m)]),
    new Invoice("INV-3", 1, [new Line("Storage", 3, 20m), new Line("Support", 1, 80m)]),
};

var allLines = invoices.SelectMany(
    inv => inv.Lines,
    (inv, line) => new { inv.Id, inv.CustomerId, line.Category, Amount = line.Qty * line.UnitPrice });

var byCategory = allLines
    .GroupBy(x => x.Category)
    .Select(g => new { Category = g.Key, Total = g.Sum(x => x.Amount), Lines = g.Count() })
    .OrderByDescending(x => x.Total);

Console.WriteLine("By Category:");
foreach (var c in byCategory)
    Console.WriteLine($"  {c.Category}: ${c.Total:F2} ({c.Lines} lines)");

var topCategory = byCategory.MaxBy(c => c.Total);
Console.WriteLine($"Top Category: {topCategory?.Category} (${topCategory?.Total:F2})");

var customerTotals = invoices
    .Join(customers, i => i.CustomerId, c => c.Id, (inv, cust) => new { cust.Name, Total = inv.Lines.Sum(l => l.Qty * l.UnitPrice) })
    .GroupBy(x => x.Name)
    .Select(g => $"{g.Key}: ${g.Sum(x => x.Total):F2}");

Console.WriteLine("By Customer: " + string.Join(" | ", customerTotals));

public sealed record Customer(int Id, string Name);
public sealed record Line(string Category, int Qty, decimal UnitPrice);
public sealed record Invoice(string Id, int CustomerId, List<Line> Lines);
