var pipeline = new OrderPipeline();
pipeline.AddPriceRule(p => p * 0.90m);              // 10% partner discount
pipeline.AddPriceRule(p => Math.Round(p * 1.08m, 2)); // 8% tax

EventHandler<OrderEventArgs> audit = (_, e) => Console.WriteLine($"[AUDIT] {e.OrderId}: {e.FinalTotal:F2}");
EventHandler<OrderEventArgs> vipAlert = (_, e) => Console.WriteLine($"[VIP] High-value order {e.OrderId} ({e.FinalTotal:F2})!");

pipeline.OrderPlaced += audit;
pipeline.HighValueOrder += vipAlert;

pipeline.PlaceOrder("O-101", 200m);
pipeline.PlaceOrder("O-102", 600m);

pipeline.OrderPlaced -= audit;
pipeline.PlaceOrder("O-103", 700m);

public sealed class OrderEventArgs(string orderId, decimal finalTotal) : EventArgs
{
    public string OrderId { get; } = orderId;
    public decimal FinalTotal { get; } = finalTotal;
}

public sealed class OrderPipeline
{
    private readonly List<Func<decimal, decimal>> _rules = [];
    public event EventHandler<OrderEventArgs>? OrderPlaced;
    public event EventHandler<OrderEventArgs>? HighValueOrder;

    public void AddPriceRule(Func<decimal, decimal> rule)
    {
        ArgumentNullException.ThrowIfNull(rule);
        _rules.Add(rule);
    }

    public decimal PlaceOrder(string orderId, decimal rawTotal)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(orderId);
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(rawTotal);

        decimal total = rawTotal;
        foreach (var rule in _rules) total = rule(total);

        var args = new OrderEventArgs(orderId, total);
        OrderPlaced?.Invoke(this, args);
        if (total >= 500m) HighValueOrder?.Invoke(this, args);
        return total;
    }
}
