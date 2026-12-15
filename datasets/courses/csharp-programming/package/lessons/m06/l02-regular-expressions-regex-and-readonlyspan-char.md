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

#### Example: Regex named groups, redaction and zero-copy ReadOnlySpan<char>

```csharp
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
```

Expected output:

```text
Date=2026-12-10, Level=ERROR, Code=503
2026-12-10 [ERROR] code=503 user=[REDACTED]
Parsed span id=1042, rest=89.50
```

- Named capture groups `(?<lvl>...)` make extracted fields self-documenting via `m.Groups["lvl"].Value`.
- `csv[..comma]` slices a `ReadOnlySpan<char>` and `int.Parse(span)` parses directly without creating a substring!
