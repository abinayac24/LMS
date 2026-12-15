## Learning objectives

By the end of this lesson you will be able to:

- explain how **Entity Framework Core (EF Core)** maps C# domain entities and LINQ queries to SQL via `DbContext` and `DbSet<T>`,
- differentiate deferred database queries (`IQueryable<T>`), change tracking, and `AsNoTracking()` read optimization,
- implement clean repository abstractions testable without a live database server.

## How EF Core bridges C# OOP and relational SQL

**EF Core** is Microsoft's modern Object-Relational Mapper (ORM). You define standard C# entity classes plus a **`DbContext`** subclass exposing `DbSet<Product>` and `DbSet<Order>` properties. When you write `await db.Products.Where(p => p.Price >= 20m).OrderBy(p => p.Name).ToListAsync(ct)`, EF Core translates the LINQ expression tree (`IQueryable<T>`) into parameterized SQL (preventing SQL injection automatically!) and materializes typed objects from the rows returned.

For read-only endpoints, chaining **`.AsNoTracking()`** skips snapshot change-tracking allocations and dramatically cuts memory usage and CPU overhead. When mutating entities, load them with tracking enabled, modify properties, and call `await db.SaveChangesAsync(ct)` to emit a single transactional `UPDATE`/`INSERT`.

## Runnable abstraction vs NuGet DbContext

Because `Microsoft.EntityFrameworkCore` lives in an external NuGet package, the EF Core `DbContext` snippet below is marked for reading alongside an ASP.NET/EF solution (`dotnet add package Microsoft.EntityFrameworkCore.Sqlite`), while the second example runs standalone to demonstrate a clean repository interface (`IProductRepository`) backed by an in-memory store with LINQ queries and optimistic concurrency checks.

## Real-world application and common mistakes

Production web APIs combine `DbContext` migrations (`dotnet ef migrations add`) with repository or service layers so business logic stays decoupled from database drivers.

Common mistakes include:
- Calling `.ToList()` BEFORE `.Where(...)`, downloading an entire SQL table into RAM before filtering! Keep `IQueryable<T>` unmaterialized until filtering, sorting, and `Skip/Take` pagination are applied.
- Causing **N+1 query explosions** inside loops when accessing lazy navigation properties instead of eager `.Include(o => o.Lines)` or direct DTO projections (`.Select(...)`).

#### Example: EF Core DbContext, AsNoTracking read and parameterized LINQ (reference snippet)

```csharp
using Microsoft.EntityFrameworkCore;

public sealed class Product
{
    public int Id { get; set; }
    public string Sku { get; set; } = "";
    public decimal Price { get; set; }
}

public sealed class StoreDbContext(DbContextOptions<StoreDbContext> options) : DbContext(options)
{
    public DbSet<Product> Products => Set<Product>();
}

// Inside an endpoint / service:
// var affordable = await db.Products
//     .AsNoTracking()
//     .Where(p => p.Price <= 50m)
//     .OrderBy(p => p.Sku)
//     .ToListAsync(ct);
```

Expected output:

```text
@@
```

- `AsNoTracking()` tells EF Core not to cache change-tracking snapshots for read-only DTO queries.
- `Where` and `OrderBy` execute inside SQL when evaluated via `ToListAsync(ct)` rather than in C# memory.

#### Example: Testable IProductRepository implementation using pure .NET 8

```csharp
IProductRepository repo = new InMemoryProductRepository();
repo.Add(new ProductItem(1, "KB-01", 79m));
repo.Add(new ProductItem(2, "MS-02", 39m));
repo.Add(new ProductItem(3, "MN-03", 249m));

var under100 = repo.FindUnderPrice(100m);
Console.WriteLine("Under $100: " + string.Join(", ", under100.Select(p => $"{p.Sku}=${p.Price:F0}")));

public sealed record ProductItem(int Id, string Sku, decimal Price);

public interface IProductRepository
{
    void Add(ProductItem item);
    IReadOnlyList<ProductItem> FindUnderPrice(decimal maxPrice);
}

public sealed class InMemoryProductRepository : IProductRepository
{
    private readonly List<ProductItem> _items = [];
    public void Add(ProductItem item) => _items.Add(item);
    public IReadOnlyList<ProductItem> FindUnderPrice(decimal maxPrice) =>
        _items.Where(p => p.Price <= maxPrice).OrderBy(p => p.Price).ToList();
}
```

Expected output:

```text
Under $100: MS-02=$39, KB-01=$79
```

- Depending on `IProductRepository` lets service code and unit tests swap between an in-memory store and a real EF Core `StoreDbContext` effortlessly.
