using System.Globalization;

string[] inputs = { "25", "abc", "3.5", "-7", "" };

foreach (string input in inputs)
{
    if (int.TryParse(input, out int value))
    {
        Console.WriteLine($"'{input}' -> {value} (doubled: {value * 2})");
    }
    else
    {
        Console.WriteLine($"'{input}' is not a whole number");
    }
}

double price = double.Parse("3.5", CultureInfo.InvariantCulture);
Console.WriteLine($"Parsed double: {price * 2}");

int parsed = int.Parse("123");
string back = parsed.ToString();
Console.WriteLine(back + "4");
Console.WriteLine(parsed + 4);
