from h import C, L, M, Q, S, links

L1 = L("Course Revision, Architecture Patterns & C#/.NET Interview Prep", 55, r"""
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
""", code=[
    C("End-to-end modern C# clean domain pattern showcase", r"""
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
""", output=r"""
Cleared total: $173.50
Cloud spend: $149.50
""", explain=r"""
- Combines immutable `sealed record`, decimal money precision, `IReadOnlyList<T>`, and LINQ aggregation in concise, warning-free C# 12.
"""),
], links=links("testing", "async"))

PRACTICE = L("Practice: Production Code Review & Bug Diagnosis", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- spot and fix subtle correctness bugs involving `decimal` precision, closure capture, deferred LINQ, and unclosed resources,
- refactor brittle procedural loops into testable, exception-safe methods with clear guard clauses,
- write clean regression checks confirming every bug fix stays green permanently.

## Guided code review drill

Inspect and fix four classic production anti-patterns in C# codebases before verifying each behavior with automated checks:
1. **Binary floating-point money bug**: IEEE-754 binary `double` cannot represent `0.1` or `0.2` exactly (`0.1 + 0.2 != 0.3`), introducing fractional cent errors across invoices and tax summations. Replacing `double` with base-10 `decimal` (`0.10m + 0.20m == 0.30m`) guarantees exact decimal rounding.
2. **Loop-closure bug**: Capturing a shared `for` loop index `i` directly inside deferred lambdas causes every callback to evaluate the post-loop counter value. Copying into a loop-local variable `int copy = i;` inside the block ensures each closure binds to its own slot.
3. **Unbuffered/undisposed writer + unmaterialized mutation bug**: Wrapping streams in `using var` flushes buffers deterministically on exit, and calling `.ToList()` materializes a stable LINQ snapshot before underlying collections mutate.
4. **Defensive empty-sequence handling**: Guarding zero denominators and chaining `.DefaultIfEmpty(0m)` before `.Average()`, `.Min()`, or `.Max()` prevents unexpected `DivideByZeroException` and `InvalidOperationException` crashes on empty inputs.

## Real-world application and common mistakes

Structured pre-merge code reviews catch these exact correctness bugs before they reach staging or production. Never test only populated happy-path lists — explicitly exercise empty collections, boundary zero/negative totals, null inputs, and failure unwind paths alongside regression assertions.
""", code=[
    C("Production bug fixes verified with regression assertions", r"""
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
""", output=r"""
Closures: 10, 20, 30
Empty avg safe: 0.00 | Decimal exact: 0.30
""", explain=r"""
- Every regression check passes deterministically: closures evaluate to `10, 20, 30`, `emptyAvg` stays `0.00`, and `0.10m + 0.20m == 0.30m`.
"""),
], links=links("linq", "testing"))

CAPSTONE = L("Capstone Project: Personal Finance & Budget Manager", 90, r"""
## Learning objectives

By the end of this capstone you will be able to:

- architect a multi-component C# application integrating domain models (`record`, `enum`), interfaces, custom exceptions, events, LINQ analytics, async file I/O, `System.Text.Json`, and unit-test assertions,
- decouple domain budgeting rules (`LedgerService`) from persistence (`ILedgerStore`) so business rules are verified independently,
- persist and reload application state cleanly across disk restarts while verifying integrity end to end.

## Capstone specification and engineering standards

Design and build a **Personal Finance & Budget Manager** CLI/service core that tracks multi-category income and expenses, enforces monthly category caps, alerts subscribers via .NET events when spending crosses 80% or 100% of a category limit, computes rich LINQ analytics, and saves/reloads its ledger asynchronously using `System.Text.Json`.

### Core components
1. **Domain types**: `enum EntryKind { Income, Expense }`, `sealed record LedgerEntry(Guid Id, DateOnly Date, EntryKind Kind, string Category, decimal Amount, string Note)`, and `sealed record BudgetAlertEventArgs`.
2. **LedgerService**: Validates non-blank categories and strictly positive `decimal` amounts (`ArgumentOutOfRangeException.ThrowIfNegativeOrZero`), maintains category budget limits (`SetBudget(category, limit)`), records transactions (`AddEntry`), raises `BudgetThresholdReached` (`EventHandler<BudgetAlertEventArgs>`) at `>= 80%` and `>= 100%` utilization, and computes category spend breakdowns + net savings rate via LINQ.
3. **Async JSON persistence (`JsonLedgerStore`)**: Implements `SaveAsync(path, entries, ct)` and `LoadAsync(path, ct)` using `JsonSerializer` with `JsonStringEnumConverter` and camelCase naming inside an isolated temp path cleaned up automatically.
4. **Automated self-verification**: Includes end-to-end test assertions confirming budget alert firing, LINQ net balance calculation, negative-amount rejection, and disk save/reload round-trip equality!

## Real-world application and common mistakes

This capstone mirrors real fintech and SaaS backend modules: immutable financial ledger entries, event-driven threshold alerts, repository/store abstraction, and JSON/database persistence backed by automated regression assertions. Avoid floating-point `double` amounts and ensure `LoadAsync` handles missing files safely.
""", assignment={
    "title": "Capstone Project: Personal Finance & Budget Manager",
    "brief": "Build an end-to-end C# Personal Finance & Budget Manager with immutable ledger records, LINQ summaries, EventHandler budget alerts, async System.Text.Json persistence, and automated verification assertions.",
    "requirements": [
        "Use `decimal` for all currency amounts and validate inputs (`ArgumentException` / `ArgumentOutOfRangeException`).",
        "Define `event EventHandler<BudgetAlertEventArgs>? BudgetThresholdReached;` firing when category expenses reach `>= 80%` or `>= 100%` of the configured budget.",
        "Implement LINQ analytics reporting total income, total expenses, net savings, and per-category expense totals sorted descending.",
        "Implement `JsonLedgerStore` with `SaveAsync` and `LoadAsync` (`System.Text.Json`, `CamelCase`, `JsonStringEnumConverter`).",
        "Run automated verification assertions covering alerts, net balance, validation errors, and JSON disk reload inside a `finally`-cleaned temp directory.",
    ],
    "rubric": [("Domain models, Decimal money & validation", 20),
               ("EventHandler budget threshold alerts", 20),
               ("LINQ category analytics & net summary", 20),
               ("Async System.Text.Json persistence & cleanup", 20),
               ("Automated assertions & clean zero-warning execution", 20)],
    "hints": [
        "Raise the alert after adding an `Expense` when a budget exists for its category and `spent / limit >= 0.80m`.",
        "Use `JsonSerializer.SerializeAsync` / `DeserializeAsync` over `FileStream` wrapped in `await using`.",
    ],
    "solution": C("Capstone Personal Finance & Budget Manager reference solution", r"""
using System.Text.Json;
using System.Text.Json.Serialization;

string workDir = Path.Combine(Path.GetTempPath(), $"cs101_capstone_{Guid.NewGuid():N}");
Directory.CreateDirectory(workDir);

try
{
    var alerts = new List<string>();
    var ledger = new LedgerService();
    ledger.SetBudget("Food", 200m);
    ledger.SetBudget("Cloud", 100m);
    ledger.BudgetThresholdReached += (_, e) =>
        alerts.Add($"{e.Category}:{e.PercentUsed:F0}%");

    ledger.AddEntry(EntryKind.Income, "Salary", 3000m, "March payroll");
    ledger.AddEntry(EntryKind.Expense, "Food", 120m, "Groceries");
    ledger.AddEntry(EntryKind.Expense, "Food", 50m, "Dinner");       // 170 / 200 = 85% -> alert!
    ledger.AddEntry(EntryKind.Expense, "Cloud", 110m, "GPU cluster"); // 110 / 100 = 110% -> alert!

    // Persist asynchronously to JSON and reload into a fresh instance
    string dbPath = Path.Combine(workDir, "ledger.json");
    var store = new JsonLedgerStore();
    await store.SaveAsync(dbPath, ledger.Entries);
    var reloaded = await store.LoadAsync(dbPath);

    var summary = ledger.GetSummary();
    Console.WriteLine($"Income=${summary.TotalIncome:F2} Expense=${summary.TotalExpense:F2} Net=${summary.NetBalance:F2}");
    foreach (var cat in summary.ByCategory)
        Console.WriteLine($"  {cat.Category}: ${cat.Spent:F2}");
    Console.WriteLine("Alerts: " + string.Join(", ", alerts));

    // Automated capstone verification assertions
    AssertEq(3000m, summary.TotalIncome);
    AssertEq(280m, summary.TotalExpense);
    AssertEq(2720m, summary.NetBalance);
    AssertEq(2, alerts.Count);
    AssertEq(ledger.Entries.Count, reloaded.Count);
    AssertEq(ledger.Entries.Sum(e => e.Amount), reloaded.Sum(e => e.Amount));

    bool rejected = false;
    try { ledger.AddEntry(EntryKind.Expense, "Food", -10m, "Bad"); }
    catch (ArgumentOutOfRangeException) { rejected = true; }
    AssertEq(true, rejected);

    Console.WriteLine("Capstone verification: ALL CHECKS PASSED");
}
finally
{
    Directory.Delete(workDir, recursive: true);
}

static void AssertEq<T>(T expected, T actual)
{
    if (!EqualityComparer<T>.Default.Equals(expected, actual))
        throw new Exception($"Assertion failed: expected {expected}, got {actual}");
}

public enum EntryKind { Income, Expense }

public sealed record LedgerEntry(
    Guid Id,
    DateOnly Date,
    EntryKind Kind,
    string Category,
    decimal Amount,
    string Note);

public sealed record CategorySpend(string Category, decimal Spent);
public sealed record LedgerSummary(decimal TotalIncome, decimal TotalExpense, decimal NetBalance, List<CategorySpend> ByCategory);

public sealed class BudgetAlertEventArgs(string category, decimal spent, decimal limit) : EventArgs
{
    public string Category { get; } = category;
    public decimal Spent { get; } = spent;
    public decimal Limit { get; } = limit;
    public decimal PercentUsed => Limit == 0m ? 0m : Math.Round(Spent / Limit * 100m, 1);
}

public sealed class LedgerService
{
    private readonly List<LedgerEntry> _entries = [];
    private readonly Dictionary<string, decimal> _budgets = new(StringComparer.OrdinalIgnoreCase);

    public IReadOnlyList<LedgerEntry> Entries => _entries.AsReadOnly();
    public event EventHandler<BudgetAlertEventArgs>? BudgetThresholdReached;

    public void SetBudget(string category, decimal monthlyLimit)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(category);
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(monthlyLimit);
        _budgets[category.Trim()] = monthlyLimit;
    }

    public LedgerEntry AddEntry(EntryKind kind, string category, decimal amount, string note = "")
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(category);
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(amount);

        var entry = new LedgerEntry(Guid.NewGuid(), new DateOnly(2026, 3, 15), kind, category.Trim(), amount, note.Trim());
        _entries.Add(entry);

        if (kind == EntryKind.Expense && _budgets.TryGetValue(entry.Category, out decimal limit))
        {
            decimal spent = _entries
                .Where(e => e.Kind == EntryKind.Expense && e.Category.Equals(entry.Category, StringComparison.OrdinalIgnoreCase))
                .Sum(e => e.Amount);
            if (spent >= limit * 0.80m)
                BudgetThresholdReached?.Invoke(this, new BudgetAlertEventArgs(entry.Category, spent, limit));
        }
        return entry;
    }

    public LedgerSummary GetSummary()
    {
        decimal income = _entries.Where(e => e.Kind == EntryKind.Income).Sum(e => e.Amount);
        decimal expense = _entries.Where(e => e.Kind == EntryKind.Expense).Sum(e => e.Amount);
        var byCat = _entries
            .Where(e => e.Kind == EntryKind.Expense)
            .GroupBy(e => e.Category, StringComparer.OrdinalIgnoreCase)
            .Select(g => new CategorySpend(g.Key, g.Sum(x => x.Amount)))
            .OrderByDescending(c => c.Spent)
            .ToList();
        return new LedgerSummary(income, expense, income - expense, byCat);
    }
}

public sealed class JsonLedgerStore
{
    private static readonly JsonSerializerOptions Opts = new()
    {
        WriteIndented = true,
        PropertyNamingPolicy = JsonNamingPolicy.CamelCase,
        PropertyNameCaseInsensitive = true,
        Converters = { new JsonStringEnumConverter() }
    };

    public async Task SaveAsync(string path, IReadOnlyList<LedgerEntry> entries, CancellationToken ct = default)
    {
        await using var fs = File.Create(path);
        await JsonSerializer.SerializeAsync(fs, entries, Opts, ct);
    }

    public async Task<List<LedgerEntry>> LoadAsync(string path, CancellationToken ct = default)
    {
        if (!File.Exists(path)) return [];
        await using var fs = File.OpenRead(path);
        return await JsonSerializer.DeserializeAsync<List<LedgerEntry>>(fs, Opts, ct) ?? [];
    }
}
""", output=r"""
Income=$3000.00 Expense=$280.00 Net=$2720.00
  Food: $170.00
  Cloud: $110.00
Alerts: Food:85%, Cloud:110%
Capstone verification: ALL CHECKS PASSED
""", explain=r"""
- Exercises every core layer of modern C# 12 / .NET 8: `decimal` money math, guard clauses, immutable `record`, `EventHandler<T>`, LINQ grouping, `await using` async JSON streams, and self-checking assertions.
"""),
})

FINAL = L("Final Assessment: C# and .NET 8 Comprehensive Exam", 45, r"""
## Learning objectives

Demonstrate mastery across the entire C# and .NET 8 curriculum: types and memory semantics, OOP and generics, LINQ execution, asynchronous programming, resource safety, and ASP.NET/EF Core architecture.

## Instructions

Complete all ten questions before consulting the detailed Answer Key. Score 8/10 or higher before treating yourself as production-ready for C# backend engineering roles.
""", quiz=[
    Q("mcq", "Which numeric type MUST be used for financial balances and currency calculations in C#?", 2,
      "`decimal` uses base-10 floating point, avoiding binary rounding drift like `0.1 + 0.2 != 0.3` present in `float` and `double`.",
      options=["double", "float", "decimal", "nint"]),
    Q("truefalse", "A `record` class in C# provides value-based `Equals` comparison and non-destructive `with` mutation out of the box.", True,
      "Unlike regular `class` types (which compare object references by default), `record` generates value equality across all public properties and supports `copy = orig with { ... }`."),
    Q("mcq", "Which interface lets you safely check `if (x.CompareTo(y) > 0)` in a generic method `Max<T>(T a, T b)`?", 1,
      "`where T : IComparable<T>` guarantees `T` implements typed `CompareTo(T? other)` cleanly without boxing.",
      options=["where T : class", "where T : IComparable<T>", "where T : new()", "where T : IDisposable"]),
    Q("short", "Explain why capturing a `for (int i = 0; i < 3; i++)` variable inside a lambda behaves differently from capturing a `foreach` loop variable in modern C#.",
      "C# shares one variable storage slot across all iterations of a `for` loop, whereas `foreach` creates a fresh scoped variable on every iteration (since C# 5).",
      "In a `for` loop, copy `int k = i;` inside the block before capturing `k`."),
    Q("mcq", "When consuming a deferred LINQ query multiple times (e.g., `.Any()`, `.Count()`, then `foreach`), what should you do to avoid re-executing the pipeline?", 0,
      "Materializing once with `.ToList()` or `.ToArray()` caches the sequence elements in memory and freezes a consistent snapshot.",
      options=["Materialize once with .ToList()", "Wrap it in async/await", "Replace IEnumerable with object[]", "Add ConfigureAwait(false)"]),
    Q("debug", "A background helper launches `StreamWriter` without `using`, throws an early exception inside a helper, and leaves the log file locked on Windows. What is the fix?",
      "Declare `using var writer = new StreamWriter(...)` so `.Dispose()` runs deterministically even when exceptions unwind the stack.",
      "`using` lowers directly to a `try { ... } finally { writer?.Dispose(); }` block."),
    Q("truefalse", "Calling `.AsNoTracking()` on a read-only EF Core `IQueryable<T>` speeds up queries and reduces allocations because EF Core skips snapshot change tracking.", True,
      "Always use `.AsNoTracking()` for read-only endpoints that only return DTOs without calling `SaveChangesAsync()`."),
    Q("mcq", "In ASP.NET Core dependency injection, which mistake triggers a captive dependency error at runtime?", 3,
      "Injecting a short-lived `Scoped` service (like EF Core `DbContext`) into a process-wide `Singleton` traps the scoped instance for the lifetime of the application.",
      options=["Injecting Singleton into Scoped", "Injecting Transient into Scoped", "Injecting Singleton into Transient", "Injecting Scoped into Singleton"]),
    Q("short", "How do you enforce a cooperative timeout on an asynchronous `HttpClient` or `Task.Delay` call without blocking any thread?",
      "Create `using var cts = new CancellationTokenSource(timeout)` and pass `cts.Token` to the async API, catching `OperationCanceledException`.",
      "Never block with `.Wait(timeout)` + `.Result` on async tasks."),
    Q("output", "What does `Task.WhenAll(t1, t2)` do if `t1` succeeds and `t2` throws, vs if BOTH `t1` and `t2` throw?",
      "`await Task.WhenAll(...)` waits for all tasks to finish, rethrowing `t2`'s exception in the first case; if multiple fail, `await` rethrows only the first unless you read `allTask.Exception.InnerExceptions`.",
      "Store `Task allTask = Task.WhenAll(...)` before awaiting if you want every inner exception."),
])

MODULE = M("Course Revision, Capstone Project and Final Assessment", "Architecture checklists, production code review drills, Personal Finance Capstone Project and Final Exam.", [
    S("Revision & Code Review", "Architecture trade-offs and production bug drills.", [L1, PRACTICE]),
    S("Capstone & Final Exam", "Personal Finance Capstone Project and comprehensive Final Assessment.", [CAPSTONE, FINAL]),
])
