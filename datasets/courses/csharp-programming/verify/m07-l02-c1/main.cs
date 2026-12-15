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
