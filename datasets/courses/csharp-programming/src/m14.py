from h import C, L, M, Q, S, links

L1 = L("LINQ Fundamentals, Deferred Execution and Core Operators", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- query any `IEnumerable<T>` collection using LINQ method syntax (`Where`, `Select`, `OrderBy`, `FirstOrDefault`, `Any`, `All`),
- compare LINQ method syntax with SQL-like query expression syntax (`from ... where ... select`),
- explain **deferred execution** versus **immediate execution** (`ToList`, `ToArray`, `Count`) and avoid repeated-enumeration bugs.

## What is Language Integrated Query (LINQ)?

**LINQ** gives C# a unified, strongly typed query model over in-memory collections (`IEnumerable<T>`), XML, and relational databases (`IQueryable<T>` in EF Core). Because every operator checks types at compile time and integrates with IDE refactoring, you get IntelliSense and compiler safety instead of fragile string-based loops or manual filter-and-sort boilerplate.

Two equivalent syntaxes exist, and both compile to the exact same extension methods in `System.Linq.Enumerable`:
- **Method syntax (fluent chaining)**: `orders.Where(o => o.Total > 100m).OrderByDescending(o => o.Total).Select(o => o.Id)` — works with every operator, including `DistinctBy`, `Take`, `Chunk`, and `Aggregate`.
- **Query syntax**: `from o in orders where o.Total > 100m orderby o.Total descending select o.Id` — often pleasant for multi-source `join` or `let` bindings.

## Deferred execution and materialization

Most LINQ operators (`Where`, `Select`, `OrderBy`, `Skip`, `Take`) use **deferred execution**: constructing the query object allocates only an iterator state machine and executes **nothing** until you iterate with `foreach` or call a **materializing** operator such as `.ToList()`, `.ToArray()`, `.Count()`, `.FirstOrDefault()`, or `.Sum()`.

If the underlying `List<T>` mutates between building the query and iterating it, the query sees the new contents. Worse, if you iterate the same unmaterialized `IEnumerable<T>` three times (for example calling `.Any()`, `.Count()`, and `foreach`), the predicate and projection run three times! Materialize once with `.ToList()` whenever you consume a query result multiple times or want a point-in-time snapshot.

## Real-world application and common mistakes

Backend services constantly filter DTO lists, paginate API responses (`Skip((page - 1) * size).Take(size)`), check existence cheaply with `.Any()` instead of `.Count() > 0`, and safely handle missing items with `.FirstOrDefault()` rather than `.First()`.

Common mistakes include:
- Calling `.Count() > 0` instead of `.Any()` (which iterates the entire sequence when checking one item suffices).
- Assuming `Where(...)` runs immediately and forgetting `.ToList()` before modifying or returning a snapshot.
- Calling `.Single()` or `.First()` on an empty sequence, triggering `InvalidOperationException`.
""", code=[
    C("Method syntax, query syntax and deferred execution", r"""
var orders = new List<Order>
{
    new("O-101", "Alice", 120m, true),
    new("O-102", "Bob", 45m, true),
    new("O-103", "Alice", 260m, false),
    new("O-104", "Cara", 180m, true),
};

// Deferred query (not evaluated yet)
var bigPaid = orders
    .Where(o => o.Paid && o.Total >= 100m)
    .OrderByDescending(o => o.Total)
    .Select(o => $"{o.Id}:{o.Customer} (${o.Total:F2})");

// Query syntax equivalent
var aliceOrders =
    from o in orders
    where o.Customer == "Alice"
    orderby o.Total descending
    select o.Id;

// Materialize snapshot before mutating source
var snapshot = bigPaid.ToList();
orders.Add(new("O-105", "Dan", 500m, true));

Console.WriteLine("Snapshot (before O-105): " + string.Join(", ", snapshot));
Console.WriteLine("Deferred re-run (sees O-105): " + string.Join(", ", bigPaid));
Console.WriteLine("Alice IDs: " + string.Join(", ", aliceOrders));
Console.WriteLine($"Any unpaid? {orders.Any(o => !o.Paid)} | First > 200: {orders.FirstOrDefault(o => o.Total > 200m)?.Id}");

public sealed record Order(string Id, string Customer, decimal Total, bool Paid);
""", output=r"""
Snapshot (before O-105): O-104:Cara ($180.00), O-101:Alice ($120.00)
Deferred re-run (sees O-105): O-105:Dan ($500.00), O-104:Cara ($180.00), O-101:Alice ($120.00)
Alice IDs: O-103, O-101
Any unpaid? True | First > 200: O-103
""", explain=r"""
- `snapshot` freezes results prior to `orders.Add(...)`, whereas re-iterating `bigPaid` evaluates against the updated list and includes `O-105`.
- `Any(o => !o.Paid)` stops immediately on the first unpaid order (`O-103`).
"""),
], links=links("linq"))

L2 = L("Grouping, Joining, Flattening (`SelectMany`) and Aggregation", 55, r"""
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
""", code=[
    C("SelectMany, GroupBy, Join and MaxBy analytics", r"""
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
""", output=r"""
By Category:
  Compute: $300.00 (2 lines)
  Storage: $80.00 (2 lines)
  Support: $80.00 (1 lines)
Top Category: Compute ($300.00)
By Customer: Northwind: $260.00 | Contoso: $200.00
""", explain=r"""
- `SelectMany` carries `inv.Id` and `inv.CustomerId` into each flattened `Line` item before grouping by `Category`.
- `Join` pairs `invoices` and `customers` cleanly in linear time without nested linear searches.
"""),
], links=links("linq"))

PRACTICE = L("Practice: LINQ Data Pipelines & Edge Cases", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- paginate and deduplicate collections cleanly using `Skip`, `Take`, `DistinctBy`, and `Chunk`,
- avoid null-collection and empty-sequence exceptions in aggregation pipelines,
- choose between `FirstOrDefault`, `SingleOrDefault`, `DefaultIfEmpty`, and `Aggregate`.

## Guided exercises

Before running your code, predict what each pipeline prints when empty sequences or duplicate keys appear:
1. **Safe pagination & `DistinctBy`**: Given product logs with duplicate SKUs, keep only the first record per SKU using `.DistinctBy(p => p.Sku)`, sort alphabetically, and display page 2 (`Skip(2).Take(2)`). Notice why ordering *after* `DistinctBy` (or *before*, if newest timestamp wins!) changes which record survives when duplicates share the same SKU key.
2. **Batching with `Chunk` and empty-sequence safety**: Split a sequence of task durations into batches of 2 using `.Chunk(2)`, report each batch's maximum duration, and use `.DefaultIfEmpty(0)` before `.Average()` so empty collections return `0.0` rather than crashing at runtime.
3. **Single-pass vs multi-pass cost**: Notice why materializing `.ToList()` after `OrderBy` avoids re-sorting the deduplicated stream when computing `Skip/Take` pages and `Chunk` batches sequentially.

## Key statement breakdown

- `events.DistinctBy(e => e.Sku)` hashes seen keys lazily without requiring a custom `IEqualityComparer<SkuHit>`.
- `orderedUnique.Skip(2).Take(2)` builds page 2 of size 2; in production APIs validate `page >= 1` and clamp `pageSize` so negative offsets never leak unexpected records.
- `emptyScores.Select(x => (double)x).DefaultIfEmpty(0).Average()` yields one fallback `0.0` element when the input array has zero items, guaranteeing safe numeric aggregation without branching.

## Real-world application and common mistakes

Pagination helpers, CSV importers that deduplicate incoming rows by email or SKU, and batch uploaders (`Chunk(100)`) rely heavily on .NET 6+ LINQ operators like `DistinctBy` and `Chunk`. Calling `.Average()`, `.Min()`, `.Max()`, or `.First()` on an empty sequence throws `InvalidOperationException` — guard empty groups, validate page boundaries defensively, and use `.DefaultIfEmpty(...)` or `.FirstOrDefault()` whenever zero-match queries are legitimate domain outcomes.
""", code=[
    C("DistinctBy, Skip/Take pagination, Chunk and DefaultIfEmpty", r"""
var events = new[]
{
    new SkuHit("SKU-C", 30),
    new SkuHit("SKU-A", 10),
    new SkuHit("SKU-A", 99), // duplicate SKU ignored by DistinctBy
    new SkuHit("SKU-D", 40),
    new SkuHit("SKU-B", 20),
};

var orderedUnique = events.DistinctBy(e => e.Sku).OrderBy(e => e.Sku).ToList();
var page2 = orderedUnique.Skip(2).Take(2);
Console.WriteLine("Page 2: " + string.Join(", ", page2.Select(e => $"{e.Sku}={e.Score}")));

foreach (var (batch, idx) in orderedUnique.Chunk(2).Select((b, i) => (b, i + 1)))
    Console.WriteLine($"Batch {idx}: max={batch.Max(x => x.Score)}");

var emptyScores = Array.Empty<int>();
double safeAvg = emptyScores.Select(x => (double)x).DefaultIfEmpty(0).Average();
Console.WriteLine($"Safe empty average: {safeAvg:F1}");

public sealed record SkuHit(string Sku, int Score);
""", output=r"""
Page 2: SKU-C=30, SKU-D=40
Batch 1: max=20
Batch 2: max=40
Safe empty average: 0.0
""", explain=r"""
- `DistinctBy(e => e.Sku)` preserves the first item encountered per unique `Sku`.
- `DefaultIfEmpty(0)` prevents `Average()` from throwing on an empty array.
"""),
], links=links("linq"))

QUIZ = L("Module 14 Assessment: LINQ & Query Operators", 25, r"""
## Learning objectives

Verify your understanding of deferred execution, materialization, flattening, grouping, joins, and safe LINQ aggregations.

## Instructions

Answer every question from memory first before checking the detailed Answer Key. Pay particular attention to when LINQ actually executes versus when it only builds an iterator pipeline, and which operators avoid quadratic lookups or empty-sequence crashes.
""", quiz=[
    Q("mcq", "Which LINQ call executes immediately and materializes results into memory?", 2,
      "`ToList()` iterates the query right away and stores results in a `List<T>`, whereas `Where`, `Select`, and `OrderBy` are deferred.",
      options=["Where(x => x > 0)", "Select(x => x * 2)", "ToList()", "OrderBy(x => x)"]),
    Q("truefalse", "Using `items.Any()` is generally more efficient than `items.Count() > 0` for checking whether a sequence is non-empty.", True,
      "`Any()` stops after reading at most one element, whereas `Count()` may walk the entire `IEnumerable<T>`."),
    Q("short", "Which operator flattens an `IEnumerable<Order>` where each `Order` contains a `List<Item>` into a single `IEnumerable<Item>`?",
      "`SelectMany` flattens one-to-many child collections into a single sequence.",
      "Using `Select` instead would produce a nested `IEnumerable<List<Item>>`."),
    Q("output", "What happens if you define `var q = nums.Where(n => n > 2);`, append `5` to `nums`, and then iterate `q`?",
      "The output includes `5` because `Where` uses deferred execution and evaluates `nums` only when iterated.",
      "To freeze results before mutating `nums`, materialize with `.ToList()`."),
    Q("debug", "A query calls `products.Max(p => p.Price)` and returns a `decimal`, but the caller wants the `Product` object itself. How do you fix it?",
      "Replace `.Max(p => p.Price)` with `.MaxBy(p => p.Price)` (available in .NET 6+).",
      "`Max` projects the numeric value, whereas `MaxBy` compares by the key and returns the source element."),
    Q("mcq", "What does `scores.DefaultIfEmpty(0).Average()` prevent on an empty `int[]`?", 1,
      "`Average()` throws `InvalidOperationException` on an empty sequence; `DefaultIfEmpty(0)` yields `[0]` so the average evaluates safely to `0`.",
      options=["NullReferenceException", "InvalidOperationException", "OverflowException", "KeyNotFoundException"]),
])

ASSIGN = L("Assignment: Sales Analytics Engine with LINQ", 55, r"""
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
""", assignment={
    "title": "Sales analytics engine with LINQ",
    "brief": "Analyze non-refunded sales across regions and categories using LINQ `Where`, `Join`, `GroupBy`, `OrderByDescending`, `MaxBy`, and `DefaultIfEmpty`.",
    "requirements": [
        "Filter out refunded transactions before joining or aggregating.",
        "Join sales with regions on `RegionId` and rank regions by revenue descending.",
        "Aggregate category revenue and units sold, then find the top category with `MaxBy`.",
        "Safely compute the average unit price for an empty category query using `DefaultIfEmpty(0m)`.",
    ],
    "rubric": [("Filtering & Join correctness", 25), ("GroupBy & revenue ranking", 25),
               ("MaxBy & safe empty-sequence handling", 20), ("Materialization & clarity", 20),
               ("Clean output & zero warnings", 10)],
    "hints": ["Materialize valid joined sales with `.ToList()` once before deriving regional and category reports."],
    "solution": C("LINQ sales analytics reference solution", r"""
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
""", output=r"""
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
""", explain=r"""
- Materializing `validJoined` once prevents repeating the `Where` + `Join` pass across three separate summaries.
- Refunded sale (`$300.00` in West) is excluded cleanly, and missing category `"Hardware"` averages safely to `$0.00`.
"""),
})

MODULE = M("LINQ and Functional Data Processing", "Deferred execution, Where/Select/SelectMany, GroupBy/Join, MaxBy and safe analytics pipelines.", [
    S("Concepts", "Core LINQ operators, deferred execution, flattening and joins.", [L1, L2]),
    S("Practice", "Pagination, DistinctBy, Chunk and empty-sequence safety.", [PRACTICE]),
    S("Assessment", "Quiz and assignment for module 14.", [QUIZ, ASSIGN]),
])
