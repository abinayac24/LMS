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
