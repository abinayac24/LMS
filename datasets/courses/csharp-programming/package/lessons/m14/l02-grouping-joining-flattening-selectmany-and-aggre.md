## Learning objectives

By the end of this lesson you will be able to:

- flatten nested collections (`Order` -> `Items`) into a single sequence using `SelectMany`,
- summarize data by category using `GroupBy` along with `Count`, `Sum`, `Average`, `MinBy`, and `MaxBy`,
- combine two sequences on a matching key using `Join` and accumulate custom totals with `Aggregate` or `ToDictionary`.

## Flattening with `SelectMany`

Suppose each `Invoice` holds a `List<LineItem>`. Calling `invoices.Select(i => i.Lines)` produces `IEnumerable<List<LineItem>>` (nested sequences). Calling **`SelectMany`** flattens all line items into one `IEnumerable<LineItem>`, and its two-argument overload lets you carry parent fields like the invoice ID into each flattened projection.

## `GroupBy`, `MaxBy` and `Join`

`GroupBy(item => item.Category)` returns `IEnumerable<IGrouping<TKey, TElement>>`. Each group exposes `.Key` and acts itself as an `IEnumerable<TElement>` on which you can compute `.Count()`, `.Sum(...)`, `.Average(...)`, or `.MaxBy(...)` (introduced in .NET 6 to return the element itself rather than just the numeric maximum).

When two separate lists share an ID — such as `customers` and `orders` sharing `CustomerId` — **`Join`** performs an inner hash join in O(n + m) time instead of a slow nested `foreach` O(n * m) scan! Whenever you want fast repeated lookup by ID, convert a sequence once with `.ToDictionary(c => c.Id)` or `.ToLookup(o => o.CustomerId)`.

## Real-world application and common mistakes

Analytics dashboards, billing rollups, search facets, and ETL pipelines rely on `SelectMany` + `GroupBy` + `Join` every day.

Common mistakes include:
- Calling `.Max(x => x.Price)` when you actually want the whole `Product` object (`MaxBy(x => x.Price)` returns the object directly).
- Writing nested loops or `.Where(...FirstOrDefault(...))` inside another loop instead of `Join` or `ToDictionary`, causing quadratic slowdowns on large datasets.
- Throwing `ArgumentException` from `ToDictionary` on duplicate keys when `ToLookup` (one-to-many) or `GroupBy` was intended.

#### Example: SelectMany, GroupBy, Join and MaxBy analytics

```csharp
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
```

Expected output:

```text
By Category:
  Compute: $300.00 (2 lines)
  Storage: $80.00 (2 lines)
  Support: $80.00 (1 lines)
Top Category: Compute ($300.00)
By Customer: Northwind: $260.00 | Contoso: $200.00
```

- `SelectMany` carries `inv.Id` and `inv.CustomerId` into each flattened `Line` item before grouping by `Category`.
- `Join` pairs `invoices` and `customers` cleanly in linear time without nested linear searches.
