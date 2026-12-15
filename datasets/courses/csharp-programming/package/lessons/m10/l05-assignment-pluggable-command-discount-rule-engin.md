## Learning objectives

- combine focused interfaces (`IRule`, `IOutputSink`), composition, property patterns, and C# 11 list patterns in a cohesive engine,
- avoid rigid inheritance trees and unsafe type casts,
- handle malformed command inputs cleanly.

## Design notes and edge cases

Build a `CommandRouter` using C# 11 list patterns to parse string command arrays (`["add", sku, qty]`, `["vip", "on"|"off"]`, `["checkout"]`) alongside a `PricingEngine` composed of `IOrderRule` rules (`BulkDiscountRule`, `VipRule`) and an `IReceiptSink` output target. Validate malformed commands, negative or zero item quantities (`when int.TryParse(...) && qty > 0`), and unknown subcommands safely without crashing the input loop. Testing with an in-memory `BufferedSink` confirms both emitted log lines and final order state deterministically, showing how constructor dependency injection decouples business rules cleanly from `Console.WriteLine`.

## Assignment: Pluggable command & rule engine

Implement `IOrderRule`, `IReceiptSink`, `PricingEngine`, and a list-pattern `CommandRouter` in C# 12.

### Requirements

1. Define `interface IOrderRule { decimal Adjust(OrderContext ctx, decimal currentTotal); }` and `interface IReceiptSink { void Write(string line); }`.
2. Implement `BulkDiscountRule` (10% off when `TotalUnits >= 5`) and `VipRule` (additional 5% off when `IsVip` is true).
3. Define `CommandRouter` using a `switch` expression with list patterns (`["add", var sku, var qtyStr]`, `["vip", "on" | "off"]`, `["checkout"]`, `_`).
4. Validate `int.TryParse` and positive quantity safely via `when` pattern guards.
5. Inject a `ConsoleReceiptSink` (or buffered sink) into `PricingEngine` and verify checkout output.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Cohesive interfaces & composition | 25 |
| Property & list pattern matching | 30 |
| Rule pipeline calculations | 25 |
| Input validation & invalid command handling | 10 |
| Clean output & zero warnings | 10 |

### Hints

- Use `["add", var sku, var q] when int.TryParse(q, out int qty) && qty > 0 => ...` inside the `switch` expression.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Command and rule engine reference solution

```csharp
var sink = new BufferedSink();
var engine = new PricingEngine([new BulkDiscountRule(), new VipRule()], sink);
var router = new CommandRouter(engine);

string[] inputs =
[
    "add KB-1 2",
    "add MS-2 4",
    "add BAD -1",
    "vip on",
    "checkout",
    "unknown cmd"
];

foreach (string line in inputs)
{
    Console.WriteLine($"> {line} => {router.Execute(line.Split(' ', StringSplitOptions.RemoveEmptyEntries))}");
}
foreach (string r in sink.Lines) Console.WriteLine("SINK: " + r);

public record OrderContext(int TotalUnits, bool IsVip);
public interface IOrderRule { decimal Adjust(OrderContext ctx, decimal currentTotal); }
public interface IReceiptSink { void Write(string line); }

public sealed class BulkDiscountRule : IOrderRule
{
    public decimal Adjust(OrderContext ctx, decimal current)
        => ctx.TotalUnits >= 5 ? current * 0.90m : current;
}

public sealed class VipRule : IOrderRule
{
    public decimal Adjust(OrderContext ctx, decimal current)
        => ctx.IsVip ? current * 0.95m : current;
}

public sealed class BufferedSink : IReceiptSink
{
    public List<string> Lines { get; } = [];
    public void Write(string line) => Lines.Add(line);
}

public sealed class PricingEngine(IReadOnlyList<IOrderRule> rules, IReceiptSink sink)
{
    private readonly Dictionary<string, decimal> _prices = new() { ["KB-1"] = 50m, ["MS-2"] = 20m };
    private readonly List<(string Sku, int Qty)> _items = [];
    public bool IsVip { get; set; }

    public bool TryAdd(string sku, int qty)
    {
        if (!_prices.ContainsKey(sku) || qty <= 0) return false;
        _items.Add((sku, qty));
        return true;
    }

    public decimal Checkout()
    {
        decimal total = _items.Sum(i => _prices[i.Sku] * i.Qty);
        int units = _items.Sum(i => i.Qty);
        var ctx = new OrderContext(units, IsVip);
        foreach (var rule in rules) total = rule.Adjust(ctx, total);
        total = Math.Round(total, 2);
        sink.Write($"Units={units}, Vip={IsVip}, Final={total:F2}");
        return total;
    }
}

public sealed class CommandRouter(PricingEngine engine)
{
    public string Execute(string[] tokens) => tokens switch
    {
        ["add", var sku, var q] when int.TryParse(q, out int qty) && engine.TryAdd(sku, qty)
            => $"Added {qty} x {sku}",
        ["add", ..] => "Invalid add arguments",
        ["vip", "on"] => (engine.IsVip = true) ? "VIP enabled" : "",
        ["vip", "off"] => !(engine.IsVip = false) ? "VIP disabled" : "",
        ["checkout"] => $"Total = {engine.Checkout():F2}",
        _ => "Unknown command"
    };
}
```

Expected output:

```text
> add KB-1 2 => Added 2 x KB-1
> add MS-2 4 => Added 4 x MS-2
> add BAD -1 => Invalid add arguments
> vip on => VIP enabled
> checkout => Total = 153.90
> unknown cmd => Unknown command
SINK: Units=6, Vip=True, Final=153.90
```

- Combines list patterns (`["add", var sku, var q]`), `when` guards, and composable `IOrderRule` + `IReceiptSink` injection cleanly.
