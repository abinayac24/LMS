using System.Globalization;
using System.Text;

string raw = "  CS-101: C# Programming  ";
string clean = raw.Trim();
Console.WriteLine($"Equal ignoring case? {clean.StartsWith("cs-101", StringComparison.OrdinalIgnoreCase)}");

var sb = new StringBuilder();
for (int i = 1; i <= 4; i++)
{
    if (i > 1) sb.Append(" | ");
    sb.Append($"item-{i}");
}
Console.WriteLine(sb.ToString());

decimal price = decimal.Parse("19.95", CultureInfo.InvariantCulture);
Console.WriteLine(string.Create(CultureInfo.InvariantCulture, $"Price: {price:F2}"));

string jsonSample = """
{"course": "CS-101", "version": 8}
""";
Console.WriteLine(jsonSample);
