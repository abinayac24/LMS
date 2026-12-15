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

#### Example: Method syntax, query syntax and deferred execution

```csharp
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
```

Expected output:

```text
Snapshot (before O-105): O-104:Cara ($180.00), O-101:Alice ($120.00)
Deferred re-run (sees O-105): O-105:Dan ($500.00), O-104:Cara ($180.00), O-101:Alice ($120.00)
Alice IDs: O-103, O-101
Any unpaid? True | First > 200: O-103
```

- `snapshot` freezes results prior to `orders.Add(...)`, whereas re-iterating `bigPaid` evaluates against the updated list and includes `O-105`.
- `Any(o => !o.Paid)` stops immediately on the first unpaid order (`O-103`).
