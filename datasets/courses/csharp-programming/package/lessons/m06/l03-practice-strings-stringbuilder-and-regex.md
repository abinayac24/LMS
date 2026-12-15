## Learning objectives

By the end of this practice lesson you will be able to:

- build multi-line formatted output efficiently with `StringBuilder`,
- write anchored `Regex` validators and text extractors,
- spot forgotten string-immutability assignments and unanchored validation regexes.

## Exercise 1 (beginner): Title-case & whitespace normalizer

Collapse multiple internal spaces into single spaces and capitalize the first letter of each word cleanly.

## Exercise 2 (intermediate): CSV line builder with `StringBuilder`

Build a 4-row CSV string using `StringBuilder` and `CultureInfo.InvariantCulture`.

## Exercise 3 (intermediate): Extracting `#hashtags` and validating SKUs

Extract all `#tags` from a post with `Regex.Matches` and validate SKUs matching `^[A-Z]{2,4}-\d{3,4}$`.

## Exercise 4 (debugging): Ignored immutable string return value

```csharp
string email = "  User@Example.COM  ";
email.Trim();
email.ToLowerInvariant();
Console.WriteLine($"[{email}]"); // BUG: still prints "[  User@Example.COM  ]"!
```

`string` methods never mutate `email` in place — they return a new string! Assign `email = email.Trim().ToLowerInvariant();`.

## Exercise 5 (advanced): Real-world scenario, zero-copy key=value parser with `ReadOnlySpan<char>`

Parse `"host=localhost;port=5432;tls=true"` by slicing `ReadOnlySpan<char>` without allocating intermediate arrays or substrings until storing the final values.

## Walkthrough and performance notes

- In Exercise 1, splitting with `StringSplitOptions.RemoveEmptyEntries` strips extra internal gaps in one pass before uppercasing each initial character via `char.ToUpperInvariant` inside a `StringBuilder`.
- In Exercise 3, passing `StringComparer.OrdinalIgnoreCase` directly to `HashSet<string>` guarantees case-insensitive deduplication (`#dotnet8` vs `#DotNet8`) without creating duplicate keys.
- In Exercise 5, looping with `IndexOf(';')` and slicing `span[..semi]` keeps traversal in zero-allocation stack memory, making it ideal for HTTP header and connection-string parsers.

## Exercise 4 debugging notes

Remember that calling `.Trim()` or `.ToLowerInvariant()` inside a pipeline without assigning the returned string reference is one of the single most common C# beginner bugs. Always verify that every transformation step captures its returned `string` (`email = email.Trim().ToLowerInvariant();`) or writes sequentially into a `StringBuilder` instance. When parsing multi-line feeds with `ReadOnlySpan<char>`, also test empty keys, missing `'='` delimiters, and trailing whitespace explicitly so malformed rows fail predictably instead of slicing invalid ranges (`ArgumentOutOfRangeException`).

#### Example: Solutions 1, 3, 4 & 5: normalization, Regex extraction, immutability fix and Span parser

```csharp
using System.Text;
using System.Text.RegularExpressions;

string messy = "   modern   c#   strings  ";
string[] words = messy.Trim().Split(' ', StringSplitOptions.RemoveEmptyEntries);
var sb = new StringBuilder();
for (int i = 0; i < words.Length; i++)
{
    if (i > 0) sb.Append(' ');
    sb.Append(char.ToUpperInvariant(words[i][0])).Append(words[i][1..]);
}
Console.WriteLine($"Ex1: {sb}");

string post = "Shipping #dotnet8 and #csharp12 today! #DotNet8";
var tags = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
foreach (Match m in Regex.Matches(post, @"#[A-Za-z0-9_]+"))
{
    tags.Add(m.Value.ToLowerInvariant());
}
Console.WriteLine("Ex3 tags: " + string.Join(", ", tags.OrderBy(t => t)));
Console.WriteLine($"SKU valid AB-123? {Regex.IsMatch("AB-123", @"^[A-Z]{2,4}-\d{3,4}$")}, bad? {Regex.IsMatch("A-12", @"^[A-Z]{2,4}-\d{3,4}$")}");

// Ex5: ReadOnlySpan<char> key=value scan
ReadOnlySpan<char> span = "host=localhost;port=5432;tls=true".AsSpan();
while (!span.IsEmpty)
{
    int semi = span.IndexOf(';');
    ReadOnlySpan<char> pair = semi >= 0 ? span[..semi] : span;
    int eq = pair.IndexOf('=');
    Console.WriteLine($"  {pair[..eq].ToString()} -> {pair[(eq + 1)..].ToString()}");
    span = semi >= 0 ? span[(semi + 1)..] : ReadOnlySpan<char>.Empty;
}
```

Expected output:

```text
Ex1: Modern C# Strings
Ex3 tags: #csharp12, #dotnet8
SKU valid AB-123? True, bad? False
  host -> localhost
  port -> 5432
  tls -> true
```

- `StringComparer.OrdinalIgnoreCase` on `HashSet<string>` deduplicates `#dotnet8` and `#DotNet8` cleanly.
