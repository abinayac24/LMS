from h import C, L, M, Q, S, links

L1 = L("Strings, Immutability, StringBuilder and Formatting", 45, r'''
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
''', code=[
    C("String interpolation, StringBuilder and OrdinalIgnoreCase", r'''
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
''', output=r"""
Equal ignoring case? True
item-1 | item-2 | item-3 | item-4
Price: 19.95
{"course": "CS-101", "version": 8}
""", explain=r'''
- C# 11 raw string literals (`"""..."""`) avoid backslash escaping for JSON or regexes.
- `CultureInfo.InvariantCulture` guarantees `.` is always used as the decimal separator regardless of OS region settings.
'''),
], links=links("strings", "stringbuilder"))

L2 = L("Regular Expressions (`Regex`) and `ReadOnlySpan<char>`", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- validate, extract named groups, and replace patterns using `System.Text.RegularExpressions.Regex`,
- prevent regex denial-of-service (ReDoS) by setting match timeouts or using non-backtracking engines,
- slice substrings with zero heap allocations using `ReadOnlySpan<char>` (`AsSpan().Slice(...)`).

## Pattern matching with `Regex`

Use `Regex` when simple `Contains`/`StartsWith`/`Split` are not expressive enough (e.g., extracting structured log fields or validating SKU codes like `^[A-Z]{2,4}-\d{3}$`):
- `Regex.IsMatch(text, pattern)` — boolean validation (always anchor with `^` and `$` when validating whole strings!).
- `Regex.Match(text, pattern)` / `Regex.Matches(...)` — extract captured groups (`match.Groups["code"].Value`).
- `Regex.Replace(text, pattern, replacement)` — redact or normalize matches.

## Zero-allocation slicing with `ReadOnlySpan<char>`

Calling `line.Substring(0, 5)` allocates a new string on the managed heap. Calling `line.AsSpan(0, 5)` creates a `ReadOnlySpan<char>` — a tiny stack-only view into the original string's characters with **zero heap allocation**, usable directly with `int.TryParse(span, out ...)` and `span.Equals("ERROR", StringComparison.Ordinal)`!

## Real-world application and common mistakes

High-throughput log parsers, telemetry scrubbers, and HTTP routers combine `ReadOnlySpan<char>` slicing with compiled or source-generated `Regex` (`[GeneratedRegex(...)]` in .NET 7+). Notice in the example below how `m.Groups["ms"].ValueSpan` lets `int.Parse` read digits directly from the original match buffer without copying temporary substring objects onto the heap.

Common mistakes:
- Always anchor whole-string validation patterns with `^...$` (note that without anchors, `Regex.IsMatch("BAD_AB-123!", @"[A-Z]{2}-\d{3}")` matches the middle slice and unexpectedly returns `true`!).
- Passing complex nested quantifiers like `(a+)+$` without a `TimeSpan.FromMilliseconds(200)` timeout exposes endpoints to ReDoS CPU spikes on malicious inputs; consider `RegexOptions.NonBacktracking` in .NET 7+ when timeouts aren't enough.
""", code=[
    C("Regex named groups, redaction and zero-copy ReadOnlySpan<char>", r"""
using System.Text.RegularExpressions;

string log = "2026-12-10 [ERROR] code=503 user=asha@shop.test";
var rx = new Regex(@"^(\d{4}-\d{2}-\d{2})\s+\[(?<lvl>[A-Z]+)\]\s+code=(?<code>\d+)");
Match m = rx.Match(log);
if (m.Success)
{
    Console.WriteLine($"Date={m.Groups[1].Value}, Level={m.Groups["lvl"].Value}, Code={m.Groups["code"].Value}");
}

string masked = Regex.Replace(log, @"[\w.+-]+@[\w-]+\.[a-z]{2,}", "[REDACTED]");
Console.WriteLine(masked);

// Zero-allocation ReadOnlySpan<char> parsing
ReadOnlySpan<char> csv = "1042,89.50".AsSpan();
int comma = csv.IndexOf(',');
int id = int.Parse(csv[..comma]);
Console.WriteLine($"Parsed span id={id}, rest={csv[(comma + 1)..].ToString()}");
""", output=r"""
Date=2026-12-10, Level=ERROR, Code=503
2026-12-10 [ERROR] code=503 user=[REDACTED]
Parsed span id=1042, rest=89.50
""", explain=r"""
- Named capture groups `(?<lvl>...)` make extracted fields self-documenting via `m.Groups["lvl"].Value`.
- `csv[..comma]` slices a `ReadOnlySpan<char>` and `int.Parse(span)` parses directly without creating a substring!
"""),
], links=links("regex", "strings"))

PRACTICE = L("Practice: Strings, StringBuilder and Regex", 55, r"""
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
""", code=[
    C("Solutions 1, 3, 4 & 5: normalization, Regex extraction, immutability fix and Span parser", r"""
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
""", output=r"""
Ex1: Modern C# Strings
Ex3 tags: #csharp12, #dotnet8
SKU valid AB-123? True, bad? False
  host -> localhost
  port -> 5432
  tls -> true
""", explain=r"""
- `StringComparer.OrdinalIgnoreCase` on `HashSet<string>` deduplicates `#dotnet8` and `#DotNet8` cleanly.
"""),
])

QUIZ = L("Quiz: Strings, StringBuilder and Regex", 20, r"""
## Learning objectives

- test your understanding of string immutability, `StringBuilder`, `StringComparison`, `CultureInfo.InvariantCulture`, `Regex`, and `ReadOnlySpan<char>`.

Answer every question before checking the answer key below.
""", quiz=[
    Q("mcq", "Why should you use `StringBuilder` when assembling thousands of strings inside a loop?", 1,
      "`string` is immutable, so repeated `+` copies the entire growing string on every iteration; `StringBuilder` uses a mutable buffer.",
      options=["StringBuilder encrypts strings", "Repeated string += causes O(N^2) allocations while StringBuilder buffers mutations", "StringBuilder runs on a background thread", "string cannot hold > 256 characters"]),
    Q("truefalse", "Calling `s.Trim();` modifies `s` in place without needing assignment.", False,
      "Strings are immutable in C#; you must write `s = s.Trim();`."),
    Q("fill", "Which `StringComparison` value performs fast, locale-independent case-insensitive comparison?", "StringComparison.OrdinalIgnoreCase",
      "`OrdinalIgnoreCase` compares characters without culture-specific casing surprises."),
    Q("mcq", "What does `line.AsSpan(0, 4)` return?", 2,
      "`AsSpan` returns a `ReadOnlySpan<char>` slice referencing the existing string memory with zero heap allocation.",
      options=["A new string copy", "A char[] array", "A zero-allocation ReadOnlySpan<char>", "A StringBuilder"]),
    Q("debug", "Why does `Regex.IsMatch(\"ID:AB-123!\", @\"[A-Z]{2}-\\d{3}\")` return `true` even though the whole input is invalid?",
      "Without `^` and `$` anchors, `Regex.IsMatch` succeeds if *any* substring matches. Write `@\"^[A-Z]{2}-\\d{3}$\"`.",
      "Always anchor whole-string validation patterns with `^` and `$`."),
    Q("mcq", "Why pass `CultureInfo.InvariantCulture` when parsing CSV decimals like `\"12.50\"`?", 0,
      "Some OS locales expect a comma `\"12,50\"` by default; `InvariantCulture` always uses `.` consistently across every machine.",
      options=["To guarantee '.' is used as the decimal separator regardless of OS locale", "To round numbers automatically", "To skip whitespace validation", "To support hexadecimal"]),
    Q("short", "Explain one advantage of C# 11 raw string literals (`\"\"\"...\"\"\"`) over regular quoted strings.",
      "Raw string literals preserve embedded double quotes, backslashes, and multi-line indentation verbatim without needing `\\\"` or `\\\\` escape sequences.",
      "Ideal for JSON, SQL, and regex snippets."),
])

ASSIGN = L("Assignment: Log & Markdown Template Processor", 55, r"""
## Learning objectives

- combine `StringBuilder`, `Regex` named groups & callbacks, `StringComparison.OrdinalIgnoreCase`, and `ReadOnlySpan<char>` in one text-processing program,
- mask sensitive emails/tokens while extracting structured summary metrics,
- handle malformed lines cleanly without throwing.

## Design notes and edge cases

Process a multi-line log batch containing timestamps, severities (`INFO`, `WARN`, `ERROR`), key=value pairs, and embedded emails. Redact all emails with `[email]`, count entries per severity case-insensitively, extract all `[ERROR]` messages using `Regex` named groups, and render an aligned summary report using `StringBuilder` and `CultureInfo.InvariantCulture`. Skip any blank or malformed lines gracefully (`if (!m.Success) continue;`) and parse numeric latency values directly via `m.Groups["ms"].ValueSpan` with `CultureInfo.InvariantCulture` so server locale differences cannot skew decimal metrics. Ensure email scrubbing runs before pattern extraction so masked addresses appear safely inside the final error summary list without leaking personal data.
""", assignment={
    "title": "Log redactor and summary builder",
    "brief": "Build a C# log processor that redacts emails via `Regex.Replace`, extracts `[ERROR]` records, parses key=value metrics via `ReadOnlySpan<char>`, and formats a `StringBuilder` summary.",
    "requirements": [
        "Redact all email addresses using `Regex.Replace` with `[email]`.",
        "Parse each line's `[LEVEL]` and message using a `Regex` with named groups (`level`, `msg`).",
        "Extract numeric `ms=<int>` latency values using `ReadOnlySpan<char>` or regex and compute average latency with `CultureInfo.InvariantCulture`.",
        "Count occurrences per severity using `Dictionary<string, int>(StringComparer.OrdinalIgnoreCase)`.",
        "Build the final aligned report using `StringBuilder`.",
    ],
    "rubric": [("Email redaction regex", 20), ("Named-group log parsing", 25),
               ("Latency extraction & InvariantCulture avg", 25), ("Case-insensitive severity counts", 15),
               ("StringBuilder formatted report", 15)],
    "hints": ["Store `StringComparer.OrdinalIgnoreCase` in the `Dictionary` constructor so `\"error\"` and `\"ERROR\"` map to the same bucket."],
    "solution": C("Log processor reference solution", r"""
using System.Globalization;
using System.Text;
using System.Text.RegularExpressions;

string[] lines =
[
    "2026-12-10 [INFO] ms=18 user=asha@app.test login ok",
    "2026-12-10 [error] ms=240 user=bilal@app.test db timeout",
    "2026-12-10 [WARN] ms=95 retry scheduled",
    "2026-12-10 [ERROR] ms=310 payment failed for cara@shop.test",
];

var emailRx = new Regex(@"[\w.+-]+@[\w-]+\.[a-z]{2,}", RegexOptions.IgnoreCase);
var lineRx = new Regex(@"^\d{4}-\d{2}-\d{2}\s+\[(?<level>[A-Za-z]+)\]\s+ms=(?<ms>\d+)\s+(?<msg>.+)$");

var counts = new Dictionary<string, int>(StringComparer.OrdinalIgnoreCase);
var errors = new List<string>();
long totalMs = 0;
int parsed = 0;

foreach (string raw in lines)
{
    string safe = emailRx.Replace(raw, "[email]");
    Match m = lineRx.Match(safe);
    if (!m.Success) continue;

    string level = m.Groups["level"].Value.ToUpperInvariant();
    int ms = int.Parse(m.Groups["ms"].ValueSpan, CultureInfo.InvariantCulture);
    string msg = m.Groups["msg"].Value;

    counts[level] = counts.GetValueOrDefault(level) + 1;
    totalMs += ms;
    parsed++;
    if (level.Equals("ERROR", StringComparison.Ordinal)) errors.Add(msg);
}

var sb = new StringBuilder();
sb.AppendLine("=== Log Summary ===");
foreach (var kv in counts.OrderBy(k => k.Key, StringComparer.Ordinal))
{
    sb.AppendLine(string.Create(CultureInfo.InvariantCulture, $"  {kv.Key,-6}: {kv.Value}"));
}
double avg = parsed > 0 ? (double)totalMs / parsed : 0.0;
sb.AppendLine(string.Create(CultureInfo.InvariantCulture, $"Avg latency: {avg:F2} ms"));
sb.AppendLine("Errors:");
foreach (string e in errors) sb.AppendLine($"  - {e}");

Console.Write(sb.ToString());
""", output=r"""
=== Log Summary ===
  ERROR : 2
  INFO  : 1
  WARN  : 1
Avg latency: 165.75 ms
Errors:
  - user=[email] db timeout
  - payment failed for [email]
""", explain=r"""
- `m.Groups["ms"].ValueSpan` passes a `ReadOnlySpan<char>` straight into `int.Parse` with zero substring allocation.
"""),
})

MODULE = M("Strings, StringBuilder and Regular Expressions", "String immutability, StringBuilder, culture-invariant formatting, Regex and ReadOnlySpan<char>.", [
    S("Concepts", "Strings, StringBuilder, Regex and spans.", [L1, L2]),
    S("Practice", "Exercises on text processing.", [PRACTICE]),
    S("Assessment", "Quiz and assignment for module 6.", [QUIZ, ASSIGN]),
])
