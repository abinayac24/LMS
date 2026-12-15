## Learning objectives

- generate and parse structured log files using `StreamWriter` and lazy `File.ReadLines`,
- summarize operational diagnostics cleanly using LINQ without holding large files in memory,
- persist a structured summary report to JSON using `JsonSerializerOptions` and clean up temp storage reliably.

## Design notes and edge cases

Write a self-contained program that:
1. Creates an isolated temporary working directory and deletes it in a `finally` block.
2. Streams 6 sample log rows (`TIMESTAMP|LEVEL|SERVICE|MS`) into `app.log` using `StreamWriter` inside a `using` block.
3. Reads `app.log` lazily with `File.ReadLines`, skips blank/malformed lines (`parts.Length != 4` or non-integer `MS`), and aggregates per-service count, error count, and average latency.
4. Serializes the resulting `LogSummaryReport` (`GeneratedUtc`, `SkippedLines`, `Services`) to `report.json` with camelCase indented formatting, reads `report.json` back with `JsonSerializer.Deserialize`, and prints the restored summary.

## Assignment: Streaming log summarizer with JSON report

Stream log lines with `StreamWriter` / `File.ReadLines`, skip malformed entries safely, and serialize/reload a typed `LogSummaryReport` JSON file.

### Requirements

1. Isolate all temporary files in a unique temp folder cleaned up in `finally`.
2. Write logs via `using var writer = new StreamWriter(...)` and read via `File.ReadLines`.
3. Count and skip malformed lines safely (`TryParse` on latency milliseconds).
4. Serialize and deserialize `LogSummaryReport` using cached `JsonSerializerOptions` (`CamelCase`, `WriteIndented = true`).

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Proper IDisposable & temp cleanup | 25 |
| Lazy File.ReadLines & malformed-line handling | 25 |
| Accurate LINQ per-service metrics | 25 |
| CamelCase JSON round-trip | 15 |
| Clean output & zero warnings | 10 |

### Hints

- Parse each line with `line.Split('|')` and `int.TryParse(parts[3], out int ms)`.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Log summarizer & JSON report reference solution

```csharp
using System.Text.Json;

var jsonOpts = new JsonSerializerOptions
{
    WriteIndented = true,
    PropertyNamingPolicy = JsonNamingPolicy.CamelCase,
    PropertyNameCaseInsensitive = true
};

string dir = Path.Combine(Path.GetTempPath(), $"cs101_logs_{Guid.NewGuid():N}");
Directory.CreateDirectory(dir);

try
{
    string logFile = Path.Combine(dir, "app.log");
    string reportFile = Path.Combine(dir, "report.json");

    using (var writer = new StreamWriter(logFile))
    {
        writer.WriteLine("2026-03-15T10:00:00Z|INFO|auth|12");
        writer.WriteLine("2026-03-15T10:00:01Z|ERROR|billing|240");
        writer.WriteLine("CORRUPTED_LINE");
        writer.WriteLine("2026-03-15T10:00:02Z|INFO|auth|18");
        writer.WriteLine("2026-03-15T10:00:03Z|INFO|billing|60");
        writer.WriteLine("2026-03-15T10:00:04Z|ERROR|auth|BAD_NUM");
    }

    int skipped = 0;
    var entries = new List<LogRow>();
    foreach (var raw in File.ReadLines(logFile))
    {
        var p = raw.Split('|');
        if (p.Length != 4 || !int.TryParse(p[3], out int ms))
        {
            skipped++;
            continue;
        }
        entries.Add(new LogRow(p[1], p[2], ms));
    }

    var services = entries
        .GroupBy(e => e.Service)
        .OrderBy(g => g.Key)
        .Select(g => new ServiceMetric(
            g.Key,
            g.Count(),
            g.Count(x => x.Level == "ERROR"),
            Math.Round(g.Average(x => x.Ms), 1)))
        .ToList();

    var report = new LogSummaryReport(skipped, services);
    File.WriteAllText(reportFile, JsonSerializer.Serialize(report, jsonOpts));

    var reloaded = JsonSerializer.Deserialize<LogSummaryReport>(File.ReadAllText(reportFile), jsonOpts)!;
    Console.WriteLine($"Skipped malformed lines: {reloaded.SkippedLines}");
    foreach (var s in reloaded.Services)
        Console.WriteLine($"  {s.Service}: count={s.Total}, errors={s.Errors}, avgMs={s.AvgMs:F1}");
}
finally
{
    Directory.Delete(dir, recursive: true);
}

public sealed record LogRow(string Level, string Service, int Ms);
public sealed record ServiceMetric(string Service, int Total, int Errors, double AvgMs);
public sealed record LogSummaryReport(int SkippedLines, List<ServiceMetric> Services);
```

Expected output:

```text
Skipped malformed lines: 2
  auth: count=2, errors=0, avgMs=15.0
  billing: count=2, errors=1, avgMs=150.0
```

- Both `"CORRUPTED_LINE"` and `"BAD_NUM"` are counted as `skipped=2` without throwing.
- Re-reading `report.json` confirms the camelCase JSON round-trip restores all service totals accurately.
