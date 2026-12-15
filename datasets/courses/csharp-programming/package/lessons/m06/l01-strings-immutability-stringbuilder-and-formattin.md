## Learning objectives

By the end of this lesson you will be able to:

- explain why `System.String` is immutable and why `StringBuilder` avoids quadratic heap churn inside loops,
- use string interpolation (`$"{val,10:F2}"`), verbatim (`@"..."`), and C# 11 raw string literals (`"""..."""`),
- compare and search strings accurately using `StringComparison.OrdinalIgnoreCase` and `CultureInfo.InvariantCulture`.

## Immutability and `StringBuilder`

In C#, a `string` is an immutable sequence of UTF-16 `char`s. Calling `s.Trim()`, `s.Replace(...)`, or `s += "x"` allocates a **brand-new string** every time! Inside a loop concatenating 10,000 lines, `s += line` copies all prior characters on every iteration ($O(N^2)$ memory traffic). Use `StringBuilder` (from `System.Text`) to append in amortized $O(1)$ and call `.ToString()` once at the end.

## Case-insensitive comparison and culture safety

Never normalize strings with `.ToLower() == other.ToLower()` — Turkish locale rules (`'i'.ToUpper() != 'I'`) can break protocol comparisons and allocate extra strings! Instead, pass `StringComparison.Ordinal` (exact code units) or `StringComparison.OrdinalIgnoreCase` to `.Equals`, `.StartsWith`, and `.Contains`. Similarly, pass `CultureInfo.InvariantCulture` when parsing/formatting machine-readable CSV numbers so decimal dots don't turn into commas on European OS locales!

## Real-world application and common mistakes

Configuration loaders, HTTP query builders, SQL audit formatters, and CSV exporters rely on `StringBuilder`, `CultureInfo.InvariantCulture`, and ordinal string comparisons so formatting stays deterministic across developer laptops and Linux containers worldwide. Passing `string.Create(CultureInfo.InvariantCulture, $"...")` interpolates decimals and dates without allocating an intermediate `FormattableString` box.

Common mistakes:
- Forgetting to capture the return value of `s.Trim()`, `s.Replace(...)`, or `s.ToUpperInvariant()` (`s.Trim();` leaves `s` completely unchanged because C# strings are immutable!).
- Parsing CSV decimals with `double.Parse(text)` without `CultureInfo.InvariantCulture`, which swaps commas and periods on non-English OS locales.
- Calling `.ToLower() == other.ToLower()` inside hot APIs instead of `StringComparison.OrdinalIgnoreCase`, risking culture bugs and extra string allocations.

#### Example: String interpolation, StringBuilder and OrdinalIgnoreCase

```csharp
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
```

Expected output:

```text
Equal ignoring case? True
item-1 | item-2 | item-3 | item-4
Price: 19.95
{"course": "CS-101", "version": 8}
```

- C# 11 raw string literals (`"""..."""`) avoid backslash escaping for JSON or regexes.
- `CultureInfo.InvariantCulture` guarantees `.` is always used as the decimal separator regardless of OS region settings.
