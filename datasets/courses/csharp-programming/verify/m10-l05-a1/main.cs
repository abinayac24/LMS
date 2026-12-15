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
