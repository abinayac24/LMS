## Learning objectives

By the end of this lesson you will be able to:

- explain reference equality (`class`) vs value-based equality (`record`),
- declare concise immutable data models with positional `record`s (`record Point(double X, double Y);`),
- create non-destructive modified copies using C# `with` expressions (`var p2 = p1 with { X = 10 };`).

## Why `record`s transformed C# data modelling

Comparing two plain `class` instances (`new Point(1, 2) == new Point(1, 2)`) returns **`false`** by default because classes compare object references! Writing `Equals`, `GetHashCode`, `==`, `!=`, and `ToString` manually for every DTO takes 40 lines of boilerplate.

A C# **`record`** generates all of that automatically based on property values:
- Positional syntax `public record Book(string Isbn, string Title, int Year);` generates `init`-only properties, a primary constructor, value equality (`==` and `Equals`), `GetHashCode`, a readable `ToString()`, and `with`-expression cloning!
- `record struct` gives value-type semantics (stack/inline allocation, zero heap allocation) with value equality too.

## Real-world application and common mistakes

API DTOs, domain events, Redux-style state snapshots, and configuration objects use `record`s everywhere because non-destructive `with` expressions fit cleanly into pure functions and immutable pipelines. Choosing between `record` (`record class`) and `class` comes down to identity vs value: an entity with changing lifecycle state (`BankAccount`, `Order`) should usually be a `class`, whereas an immutable value snapshot (`Book`, `Money`, `Address`) excels as a `record` or `readonly record struct`.

Common mistakes to watch out for:
- Putting a mutable `List<T>` inside a `record` and expecting deep collection equality — `record` equality compares the `List<T>` reference by pointer identity, not element-by-element! Keep `record` properties immutable scalars or other records.
- Forgetting that positional `record Point(int X, int Y)` parameters default to `public init` properties, whereas primary constructor parameters on a regular `class` stay private fields unless exposed explicitly.

#### Example: record value equality, ToString and non-destructive with expressions

```csharp
var b1 = new Book("978-01", "CLR via C#", 2012);
var b2 = new Book("978-01", "CLR via C#", 2012);
var b3 = b1 with { Year = 2024 };

Console.WriteLine($"b1 == b2: {b1 == b2}");
Console.WriteLine($"ReferenceEquals(b1, b2): {ReferenceEquals(b1, b2)}");
Console.WriteLine(b1);
Console.WriteLine(b3);

// Class still uses reference equality by default
var p1 = new MutablePoint(1, 2);
var p2 = new MutablePoint(1, 2);
Console.WriteLine($"Class == : {p1 == p2}");

public record Book(string Isbn, string Title, int Year);
public class MutablePoint(int x, int y) { public int X { get; set; } = x; public int Y { get; set; } = y; }
```

Expected output:

```text
b1 == b2: True
ReferenceEquals(b1, b2): False
Book { Isbn = 978-01, Title = CLR via C#, Year = 2012 }
Book { Isbn = 978-01, Title = CLR via C#, Year = 2024 }
Class == : False
```

- `b1 == b2` is `true` even though `ReferenceEquals(b1, b2)` is `false`.
- `b1 with { Year = 2024 }` creates a fresh `Book` instance without mutating `b1`.
