## Learning objectives

By the end of this lesson you will be able to:

- synthesize modern C# 12 / .NET 8 design idioms (`record`, `Span<T>`, LINQ, `async`/`await`, DI, `IDisposable`) into cohesive backend architecture,
- explain trade-offs clearly in technical interviews (`class` vs `struct` vs `record`, `IEnumerable<T>` vs `IQueryable<T>`, `Task` vs `ValueTask`),
- audit C# codebases rapidly for common production traps (sync-over-async, captive DI dependencies, deferred-query N+1 bugs, undisposed streams).

## C# and .NET mental model checklist

Across all 18 modules of this course you progressed from variables and control flow through object-oriented design, generics, LINQ, async I/O, and ASP.NET Core testing. Keep these core engineering trade-offs sharp for architecture reviews and interviews:

1. **Value vs Reference vs Record semantics**: Use `class` for stateful entities with identity and lifecycle, `readonly record struct` for small short-lived value payloads (`<= 16` bytes), and `sealed record` for immutable DTOs with built-in value equality and `with`-expressions. Mark non-inherited classes `sealed` by default so the JIT can devirtualize calls cleanly.
2. **Money and invariants**: Always represent currency with `decimal` (`0.10m`), never IEEE-754 binary `double`, and validate constructor/method boundaries immediately via `ArgumentNullException.ThrowIfNull`, `ArgumentException.ThrowIfNullOrWhiteSpace`, and `ArgumentOutOfRangeException.ThrowIfNegativeOrZero`.
3. **`IEnumerable<T>` vs `IQueryable<T>`**: `IEnumerable<T>` executes LINQ delegates in .NET memory using deferred iterators; `IQueryable<T>` builds an expression tree translated into SQL by providers like EF Core. Never materialize `.ToList()` before `.Where`/`.Skip`/`.Take` on database queries.
4. **Async & resource lifecycles**: Never block on `.Result`/`.Wait()` ("sync-over-async"), always propagate `CancellationToken` to async boundaries, prefer `Parallel.ForEachAsync` for bounded concurrency, and wrap every `IDisposable` handle (`StreamWriter`, `HttpClient` via `IHttpClientFactory`, `CancellationTokenSource`) in `using`.

## Real-world application and interview readiness

Senior .NET interviews rarely ask trivia alone — interviewers hand you a flaky service class with undisposed handles, `double` rounding drift, `async void` crashes, or unmaterialized LINQ side effects and ask you to diagnose and refactor it cleanly under time pressure.

Common mistakes include:
- Creating `new HttpClient()` inside a `using` block inside tight per-request loops (causing TCP `TIME_WAIT` socket exhaustion instead of reusing `IHttpClientFactory`).
- Using `catch (Exception)` indiscriminately instead of domain-specific checks or `OperationCanceledException` guards.
- Returning mutable `List<T>` internals instead of `IReadOnlyList<T>` encapsulation.

#### Example: End-to-end modern C# clean domain pattern showcase

```csharp
IReadOnlyList<Payment> payments =
[
    new("P-01", "Cloud", 149.50m, true),
    new("P-02", "Domains", 24.00m, true),
    new("P-03", "Support", 99.00m, false),
];

decimal paidTotal = payments.Where(p => p.Cleared).Sum(p => p.Amount);
var byCategory = payments
    .GroupBy(p => p.Category)
    .ToDictionary(g => g.Key, g => g.Sum(x => x.Amount));

Console.WriteLine($"Cleared total: ${paidTotal:F2}");
Console.WriteLine("Cloud spend: $" + byCategory.GetValueOrDefault("Cloud", 0m).ToString("F2"));

public sealed record Payment(string Id, string Category, decimal Amount, bool Cleared);
```

Expected output:

```text
Cleared total: $173.50
Cloud spend: $149.50
```

- Combines immutable `sealed record`, decimal money precision, `IReadOnlyList<T>`, and LINQ aggregation in concise, warning-free C# 12.
