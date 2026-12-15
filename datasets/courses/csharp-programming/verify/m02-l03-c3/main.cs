using System.Globalization;

// Use the invariant culture so the output is the same on every computer.
CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;

Console.WriteLine(Math.Sqrt(144));
Console.WriteLine(Math.Pow(2, 10));
Console.WriteLine(Math.Abs(-7.5));
Console.WriteLine(Math.Max(3, 9));
Console.WriteLine(Math.Round(3.14159, 2));
Console.WriteLine(Math.Floor(-2.5));
Console.WriteLine(Math.Ceiling(2.1));
Console.WriteLine(Math.Clamp(120, 0, 100));
Console.WriteLine(Math.PI.ToString("F4"));

double total = 1234.5;
Console.WriteLine($"F2: {total:F2}");
Console.WriteLine($"N2: {total:N2}");
Console.WriteLine($"F0: {total:F0}");
Console.WriteLine($"D5: {42:D5}");
Console.WriteLine($"[{42,6}] [{42,-6}] [{total,10:F1}]");
