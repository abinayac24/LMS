## Learning objectives

- combine `Func` transformation steps, `Action` handlers, and `event EventHandler<T>` domain notifications in a clean order-processing workflow,
- track subscribers safely and detach handlers via `IDisposable` or `-=`,
- compute order totals through composable delegate steps without hardcoding business rules.

## Design notes and edge cases

Build an `OrderPipeline` that accepts `Func<decimal, decimal>` pricing steps (`AddPriceRule`), processes orders (`PlaceOrder(id, rawTotal)`), and raises `OrderPlaced` (`EventHandler<OrderEventArgs>`) and `HighValueOrder` events when final total `>= 500m`. Attach an audit logger and a high-value alert listener, then unsubscribe one listener via `-=` and verify subsequent events only notify active subscribers. Guard against null rules (`ArgumentNullException.ThrowIfNull`), blank order IDs, and non-positive order totals upfront so invalid data never corrupts totals or triggers false VIP alerts. Notice also how checking `total >= 500m` *after* running discounts ensures borderline orders falling below threshold do not emit noisy high-value notifications.

## Assignment: Event-driven order pipeline

Implement `OrderPipeline` combining `Func<decimal, decimal>` pricing steps and `event EventHandler<OrderEventArgs>` notifications with clean subscribe/unsubscribe tests.

### Requirements

1. Define `OrderEventArgs(string OrderId, decimal FinalTotal) : EventArgs`.
2. `OrderPipeline` supports `AddPriceRule(Func<decimal, decimal> rule)` applied in registration order.
3. Raise `OrderPlaced` for every valid order (`rawTotal > 0`) and `HighValueOrder` when `finalTotal >= 500m`.
4. Validate `rawTotal <= 0` with `ArgumentOutOfRangeException.ThrowIfNegativeOrZero`.
5. Demonstrate attaching two listeners, placing two orders, detaching one listener with `-=`, and placing a third order.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Composable Func pricing rules | 25 |
| Standard EventHandler<T> declarations | 25 |
| Safe ?.Invoke & threshold check | 20 |
| Subscribe & unsubscribe demonstration | 20 |
| Clean output & zero warnings | 10 |

### Hints

- Store pricing rules in a private `List<Func<decimal, decimal>>` and fold them sequentially over `rawTotal`.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Event-driven order pipeline reference solution

```csharp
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
```

Expected output:

```text
[AUDIT] O-101: 194.40
[AUDIT] O-102: 583.20
[VIP] High-value order O-102 (583.20)!
[VIP] High-value order O-103 (680.40)!
```

- `O-101` (`194.40`) triggers `[AUDIT]`, `O-102` (`583.20`) triggers both `[AUDIT]` and `[VIP]`, and after `OrderPlaced -= audit`, `O-103` (`680.40`) triggers only `[VIP]`.
