object[] events =
[
    new LoginEvent("Asha", true),
    new LoginEvent("Bilal", false),
    new PurchaseEvent(250m, true),
    "ping"
];

foreach (object ev in events)
{
    string msg = ev switch
    {
        LoginEvent { Success: true, User: var u } => $"Login ok: {u}",
        LoginEvent { Success: false, User: var u } => $"Login failed: {u}",
        PurchaseEvent { Vip: true, Amount: >= 100m } => "VIP high-value order",
        PurchaseEvent p => $"Order {p.Amount:F2}",
        string s when s.Length > 0 => $"Text: {s}",
        _ => "Unknown"
    };
    Console.WriteLine(msg);
}

// List patterns
int[] nums = [10, 20, 30, 40];
Console.WriteLine(nums is [10, .., 40] ? "Starts 10, ends 40" : "No match");

public record LoginEvent(string User, bool Success);
public record PurchaseEvent(decimal Amount, bool Vip);
