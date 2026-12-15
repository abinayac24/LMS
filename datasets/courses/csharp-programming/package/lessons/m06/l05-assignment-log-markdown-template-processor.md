## Learning objectives

- combine `StringBuilder`, `Regex` named groups & callbacks, `StringComparison.OrdinalIgnoreCase`, and `ReadOnlySpan<char>` in one text-processing program,
- mask sensitive emails/tokens while extracting structured summary metrics,
- handle malformed lines cleanly without throwing.

## Design notes and edge cases

Process a multi-line log batch containing timestamps, severities (`INFO`, `WARN`, `ERROR`), key=value pairs, and embedded emails. Redact all emails with `[email]`, count entries per severity case-insensitively, extract all `[ERROR]` messages using `Regex` named groups, and render an aligned summary report using `StringBuilder` and `CultureInfo.InvariantCulture`. Skip any blank or malformed lines gracefully (`if (!m.Success) continue;`) and parse numeric latency values directly via `m.Groups["ms"].ValueSpan` with `CultureInfo.InvariantCulture` so server locale differences cannot skew decimal metrics. Ensure email scrubbing runs before pattern extraction so masked addresses appear safely inside the final error summary list without leaking personal data.

## Assignment: Log redactor and summary builder

Build a C# log processor that redacts emails via `Regex.Replace`, extracts `[ERROR]` records, parses key=value metrics via `ReadOnlySpan<char>`, and formats a `StringBuilder` summary.

### Requirements

1. Redact all email addresses using `Regex.Replace` with `[email]`.
2. Parse each line's `[LEVEL]` and message using a `Regex` with named groups (`level`, `msg`).
3. Extract numeric `ms=<int>` latency values using `ReadOnlySpan<char>` or regex and compute average latency with `CultureInfo.InvariantCulture`.
4. Count occurrences per severity using `Dictionary<string, int>(StringComparer.OrdinalIgnoreCase)`.
5. Build the final aligned report using `StringBuilder`.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Email redaction regex | 20 |
| Named-group log parsing | 25 |
| Latency extraction & InvariantCulture avg | 25 |
| Case-insensitive severity counts | 15 |
| StringBuilder formatted report | 15 |

### Hints

- Store `StringComparer.OrdinalIgnoreCase` in the `Dictionary` constructor so `"error"` and `"ERROR"` map to the same bucket.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Log processor reference solution

```csharp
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
```

Expected output:

```text
=== Log Summary ===
  ERROR : 2
  INFO  : 1
  WARN  : 1
Avg latency: 165.75 ms
Errors:
  - user=[email] db timeout
  - payment failed for [email]
```

- `m.Groups["ms"].ValueSpan` passes a `ReadOnlySpan<char>` straight into `int.Parse` with zero substring allocation.
