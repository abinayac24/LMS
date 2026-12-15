## Learning objectives

By the end of this practice lesson you will be able to:

- design invariant-enforcing classes with computed properties and protected collections,
- use `record`s and `with` expressions for clean immutable domain values,
- diagnose recursive property getter bugs and mutable exposed lists.

## Exercise 1 (beginner): `Rectangle` with computed properties

Create `Rectangle(double width, double height)` validating positive dimensions and exposing computed `Area` and `Perimeter` properties.

## Exercise 2 (intermediate): `Order` record with `with` discount

Create `public record OrderLine(string Sku, int Qty, decimal UnitPrice)` with a computed `LineTotal => Qty * UnitPrice`, and test non-destructive updates with `with`.

## Exercise 3 (intermediate): Safe encapsulated `Playlist`

Create `Playlist` keeping `#tracks` private (`List<string>`), exposing `AddTrack(string)` (rejecting blank/duplicates) and `IReadOnlyList<string> Tracks`.

## Exercise 4 (debugging): Infinite property recursion

```csharp
class User
{
    public string Name
    {
        get => Name; // BUG: calls itself recursively until StackOverflowException!
        init => Name = value;
    }
}
```

Use an auto-property `public string Name { get; init; }` or an explicit backing field `private string _name;`!

## Exercise 5 (advanced): Real-world scenario, immutable `Money` record struct

Implement `public readonly record struct Money(long Cents, string Currency)` with an `Add(Money other)` method that throws `InvalidOperationException` on currency mismatch. Modeling currency amounts as integer minor units (`long Cents`) paired with their ISO currency code prevents rounding drift and stops invalid `USD + EUR` arithmetic at the boundary.

## Walkthrough and design notes

Notice how primary constructor validation in `Rectangle(double width, double height)` runs right during property initialization (`width > 0 ? width : throw ...`), keeping constructors short without skipping safety checks. Meanwhile, `OrderLine` leverages a computed expression-bodied property `LineTotal => Qty * UnitPrice` so updating `Qty` via `with` keeps `LineTotal` automatically consistent without duplicating stored totals, and `Playlist` guards its `_tracks` collection cleanly behind `IReadOnlyList<string>`.

#### Example: Solutions 1, 2, 3 & 5: Rectangle, OrderLine, Playlist and Money record struct

```csharp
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
```

Expected output:

```text
Ex1: Area=14.00, Perim=15.00
Ex2: l1=150.00, l2=225.00
Ex3: Focus (2): Track A, Track B
Ex5: USD 20.00
```

- `readonly record struct Money` lives on the stack (zero heap allocation) while still providing value equality and `ToString()` formatting.
