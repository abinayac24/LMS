var rect = new Rectangle(3.5, 4.0);
Console.WriteLine($"Ex1: Area={rect.Area:F2}, Perim={rect.Perimeter:F2}");

var l1 = new OrderLine("KB-1", 2, 75.00m);
var l2 = l1 with { Qty = 3 };
Console.WriteLine($"Ex2: l1={l1.LineTotal:F2}, l2={l2.LineTotal:F2}");

var pl = new Playlist("Focus");
pl.AddTrack("Track A");
pl.AddTrack("Track A"); // duplicate ignored
pl.AddTrack("Track B");
Console.WriteLine($"Ex3: {pl.Title} ({pl.Tracks.Count}): {string.Join(", ", pl.Tracks)}");

var m1 = new Money(1250, "USD");
var m2 = new Money(750, "USD");
Console.WriteLine($"Ex5: {m1.Add(m2)}");

public class Rectangle(double width, double height)
{
    public double Width { get; } = width > 0 ? width : throw new ArgumentOutOfRangeException(nameof(width));
    public double Height { get; } = height > 0 ? height : throw new ArgumentOutOfRangeException(nameof(height));
    public double Area => Width * Height;
    public double Perimeter => 2 * (Width + Height);
}

public record OrderLine(string Sku, int Qty, decimal UnitPrice)
{
    public decimal LineTotal => Qty * UnitPrice;
}

public class Playlist(string title)
{
    private readonly List<string> _tracks = [];
    public string Title { get; } = title;
    public IReadOnlyList<string> Tracks => _tracks;
    public bool AddTrack(string name)
    {
        if (string.IsNullOrWhiteSpace(name) || _tracks.Contains(name, StringComparer.OrdinalIgnoreCase)) return false;
        _tracks.Add(name.Trim());
        return true;
    }
}

public readonly record struct Money(long Cents, string Currency)
{
    public Money Add(Money other)
        => Currency == other.Currency
            ? new Money(Cents + other.Cents, Currency)
            : throw new InvalidOperationException($"Currency mismatch: {Currency} vs {other.Currency}");
    public override string ToString() => $"{Currency} {Cents / 100m:F2}";
}
