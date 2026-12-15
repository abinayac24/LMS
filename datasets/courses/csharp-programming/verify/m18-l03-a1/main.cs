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
