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

## Assignment: Capstone Project: Personal Finance & Budget Manager

Build an end-to-end C# Personal Finance & Budget Manager with immutable ledger records, LINQ summaries, EventHandler budget alerts, async System.Text.Json persistence, and automated verification assertions.

### Requirements

1. Use `decimal` for all currency amounts and validate inputs (`ArgumentException` / `ArgumentOutOfRangeException`).
2. Define `event EventHandler<BudgetAlertEventArgs>? BudgetThresholdReached;` firing when category expenses reach `>= 80%` or `>= 100%` of the configured budget.
3. Implement LINQ analytics reporting total income, total expenses, net savings, and per-category expense totals sorted descending.
4. Implement `JsonLedgerStore` with `SaveAsync` and `LoadAsync` (`System.Text.Json`, `CamelCase`, `JsonStringEnumConverter`).
5. Run automated verification assertions covering alerts, net balance, validation errors, and JSON disk reload inside a `finally`-cleaned temp directory.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Domain models, Decimal money & validation | 20 |
| EventHandler budget threshold alerts | 20 |
| LINQ category analytics & net summary | 20 |
| Async System.Text.Json persistence & cleanup | 20 |
| Automated assertions & clean zero-warning execution | 20 |

### Hints

- Raise the alert after adding an `Expense` when a budget exists for its category and `spent / limit >= 0.80m`.
- Use `JsonSerializer.SerializeAsync` / `DeserializeAsync` over `FileStream` wrapped in `await using`.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Capstone Personal Finance & Budget Manager reference solution

```csharp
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
```

Expected output:

```text
Income=$3000.00 Expense=$280.00 Net=$2720.00
  Food: $170.00
  Cloud: $110.00
Alerts: Food:85%, Cloud:110%
Capstone verification: ALL CHECKS PASSED
```

- Exercises every core layer of modern C# 12 / .NET 8: `decimal` money math, guard clauses, immutable `record`, `EventHandler<T>`, LINQ grouping, `await using` async JSON streams, and self-checking assertions.
