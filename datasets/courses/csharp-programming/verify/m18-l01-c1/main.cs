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
