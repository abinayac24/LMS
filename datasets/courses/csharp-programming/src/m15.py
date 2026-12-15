from h import C, L, M, Q, S, links

L1 = L("Paths, Directories, Files and Stream I/O", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- construct cross-platform paths safely using `Path.Combine` and `Path.GetFullPath` instead of string concatenation,
- read and write files with high-level `File` helpers for small payloads and streaming `StreamReader`/`StreamWriter` for large files,
- ensure deterministic file-handle cleanup using `using` declarations (`IDisposable`) so OS descriptors never leak.

## Cross-platform paths with `System.IO.Path`

Never concatenate file paths manually with `"\\"` or `"/"`. Windows uses `\` while Linux containers and macOS use `/`. **`Path.Combine(baseDir, "logs", "app.csv")`** uses the host OS separator automatically, while `Path.GetExtension`, `Path.GetFileNameWithoutExtension`, and `Path.ChangeExtension` parse filenames reliably without brittle string slicing.

## High-level `File` vs streaming `StreamReader` / `StreamWriter`

Choose the right I/O abstraction based on file size:
- **Small config or text files**: `File.WriteAllText`, `File.ReadAllText`, `File.ReadAllLines`, and `File.AppendAllLines` are concise and safe.
- **Large log files or exports**: `File.ReadAllText` loads the entire file into RAM at once. Instead, stream line by line with **`File.ReadLines`** (lazy `IEnumerable<string>`) or **`using var reader = new StreamReader(path)`** and **`using var writer = new StreamWriter(path)`**.

Because `StreamReader` and `StreamWriter` wrap native OS file handles (`SafeFileHandle`), leaving them unclosed locks the file on Windows or exhausts file descriptors on Linux. Prefixing the variable with **`using var`** (C# 8+ declaration syntax) guarantees `.Dispose()` runs at the end of the enclosing scope, even when an exception occurs!

## Real-world application and common mistakes

CLI utilities, log analyzers, ETL batch processors, and backup scripts rely on streaming `File.ReadLines` + `StreamWriter` inside isolated `Path.Combine` directories so memory usage stays constant regardless of file size.

Common mistakes include:
- Hardcoding `"C:\\temp\\..."` or `"/"` separators, breaking portability between Windows dev machines and Linux Docker deployments.
- Forgetting `using` on `StreamWriter`, leaving buffered data unflushed and truncated on disk.
- Calling `File.ReadAllLines` on multi-gigabyte logs instead of `File.ReadLines`.
""", code=[
    C("Path.Combine, Directory, StreamWriter and lazy File.ReadLines", r"""
string workDir = Path.Combine(Path.GetTempPath(), $"cs101_io_{Guid.NewGuid():N}");
Directory.CreateDirectory(workDir);

try
{
    string logPath = Path.Combine(workDir, "events.csv");
    using (var writer = new StreamWriter(logPath, append: false, System.Text.Encoding.UTF8))
    {
        writer.WriteLine("level,message");
        writer.WriteLine("INFO,Service started");
        writer.WriteLine("ERROR,Timeout contacting cache");
        writer.WriteLine("INFO,Retry succeeded");
    } // writer flushed & disposed here before reading!

    var errors = File.ReadLines(logPath)
        .Skip(1)
        .Where(line => line.StartsWith("ERROR,", StringComparison.Ordinal))
        .ToList();

    Console.WriteLine($"File name: {Path.GetFileName(logPath)} | Extension: {Path.GetExtension(logPath)}");
    Console.WriteLine($"Error rows: {errors.Count} -> {errors[0]}");
}
finally
{
    if (Directory.Exists(workDir)) Directory.Delete(workDir, recursive: true);
}
""", output=r"""
File name: events.csv | Extension: .csv
Error rows: 1 -> ERROR,Timeout contacting cache
""", explain=r"""
- Wrapping `StreamWriter` in a `using` block flushes buffers and closes the file handle before `File.ReadLines` reads it.
- The `finally` block guarantees temporary directory cleanup even if an error is thrown.
"""),
], links=links("files"))

L2 = L("JSON Serialization with `System.Text.Json`", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- serialize and deserialize C# objects and records cleanly using `JsonSerializer.Serialize` and `JsonSerializer.Deserialize<T>`,
- configure `JsonSerializerOptions` (`PropertyNamingPolicy = JsonNamingPolicy.CamelCase`, `WriteIndented`, `PropertyNameCaseInsensitive`) and reuse the options instance,
- control JSON shape with `[JsonPropertyName]`, `[JsonIgnore]`, and `JsonStringEnumConverter` for human-readable enums.

## Modern .NET JSON: `System.Text.Json`

Since .NET Core 3.0, **`System.Text.Json`** is the built-in, high-performance, allocation-friendly JSON library included in the base runtime (no external NuGet package required).

By default, `JsonSerializer` emits compact JSON and matches C# PascalCase property names (`FirstName` -> `"FirstName"`). Web APIs and JavaScript frontends almost always expect **camelCase** (`"firstName"`), readable string enums (`"Pending"` instead of `1`), and indented formatting for configuration files.

Configure those rules once in a **`static readonly JsonSerializerOptions`** instance! Why reuse it? Each `JsonSerializerOptions` caches compiled property metadata internally — allocating `new JsonSerializerOptions(...)` inside every HTTP request or loop throws away that cache and hurts throughput.

## Null safety on `Deserialize<T>`

`JsonSerializer.Deserialize<T>(json, options)` returns **`T?`** because valid JSON input `"null"` deserializes to `null`. Always null-check the return value (or use `?? throw new InvalidDataException(...)`) instead of suppressing nullable warnings blindly with `!`.

## Real-world application and common mistakes

REST clients, microservice configuration loaders, local CLI state caches, and event-bus payloads serialize DTOs and immutable `record` models via `System.Text.Json`.

Common mistakes include:
- Creating `new JsonSerializerOptions` per call instead of caching a single shared instance.
- Expecting private fields without public getters/setters or constructor parameters to serialize by default (`JsonSerializer` serializes public properties unless `[JsonInclude]` is added).
- Forgetting `JsonStringEnumConverter`, causing APIs to emit magic integers (`0`, `1`) instead of enum names.
""", code=[
    C("JsonSerializer with CamelCase, enums, attributes and null-safe deserialize", r"""
using System.Text.Json;
using System.Text.Json.Serialization;

var options = new JsonSerializerOptions
{
    WriteIndented = true,
    PropertyNamingPolicy = JsonNamingPolicy.CamelCase,
    PropertyNameCaseInsensitive = true,
    Converters = { new JsonStringEnumConverter() }
};

var job = new ExportJob(101, JobStatus.Completed, "secret-token-xyz", DateTime.SpecifyKind(new DateTime(2026, 3, 15, 9, 30, 0), DateTimeKind.Utc));
string json = JsonSerializer.Serialize(job, options);
Console.WriteLine(json);

var restored = JsonSerializer.Deserialize<ExportJob>(json, options)
    ?? throw new InvalidOperationException("Null JSON payload");
Console.WriteLine($"Restored #{restored.JobId} status={restored.Status} token={restored.InternalToken ?? "<ignored>"}");

public enum JobStatus { Queued, Running, Completed }

public sealed record ExportJob(
    [property: JsonPropertyName("id")] int JobId,
    JobStatus Status,
    [property: JsonIgnore] string? InternalToken,
    DateTime CreatedUtc);
""", output=r"""
{
  "id": 101,
  "status": "Completed",
  "createdUtc": "2026-03-15T09:30:00Z"
}
Restored #101 status=Completed token=<ignored>
""", explain=r"""
- `[property: JsonPropertyName("id")]` maps positional record property `JobId` to `"id"`, while `[property: JsonIgnore]` excludes `InternalToken` from serialized output.
- `JsonStringEnumConverter` serializes `JobStatus.Completed` as `"Completed"` rather than `2`.
"""),
], links=links("files", "json"))

PRACTICE = L("Practice: Safe File Processing & Config Persistence", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- prevent path-traversal vulnerabilities when combining base directories with untrusted filenames,
- persist and reload typed records cleanly to disk using `System.Text.Json` and `File` helpers,
- stream-transform structured text files while computing line counts and validation diagnostics.

## Guided exercises

1. **Path-traversal guard (`ResolveSafePath`)**: Write a helper `ResolveSafePath(string rootDir, string untrustedName)` that normalizes both the workspace root and the candidate target path with `Path.GetFullPath`. Ensure the canonical root ends with `Path.DirectorySeparatorChar`, verify `targetFull.StartsWith(rootFull, ...)` using `StringComparison.OrdinalIgnoreCase` on Windows or `Ordinal` on Linux, and throw `UnauthorizedAccessException` whenever an attacker supplies `"../"`, `".."`, or rooted inputs like `"/etc/passwd"`.
2. **Round-trip JSON state**: Save a typed array of configuration entries to disk via `JsonSerializer.Serialize` inside the validated path, reload it with `JsonSerializer.Deserialize<string[]>`, coalesce `null` with `?? []`, and verify every entry matches after cleanup inside `finally`.
3. **Sibling-prefix boundary check**: Trace carefully what happens if `rootFull` is `"/srv/app"` without a trailing separator and a caller requests `"../app-secrets/key.txt"` (`"/srv/app-secrets/key.txt"` starts with `"/srv/app"` even though it escaped the folder!). Always append `Path.DirectorySeparatorChar` before prefix comparison.

## Real-world application and common mistakes

Whenever a web download endpoint or archive extractor accepts `?file=report.csv`, passing `file` straight into `Path.Combine("/data", file)` allows `"../secrets.json"` or even rooted paths such as `"/etc/shadow"` (because `Path.Combine` completely discards earlier base segments whenever a later argument begins with `/` or a Windows drive letter!). Always normalize via `Path.GetFullPath`, check canonical directory prefixes cleanly, and clean temporary test folders inside `finally` blocks so aborted runs do not fill server temp disks.
""", code=[
    C("Path-traversal guard and JSON round-trip", r"""
using System.Text.Json;

string root = Path.Combine(Path.GetTempPath(), $"cs101_safe_{Guid.NewGuid():N}");
Directory.CreateDirectory(root);

try
{
    string ok = ResolveSafePath(root, "prefs.json");
    File.WriteAllText(ok, JsonSerializer.Serialize(new[] { "theme=dark", "lang=en" }));
    var loaded = JsonSerializer.Deserialize<string[]>(File.ReadAllText(ok)) ?? [];
    Console.WriteLine($"Loaded {loaded.Length} prefs from safe path");

    foreach (var bad in new[] { "../escape.txt", "/etc/passwd" })
    {
        try
        {
            ResolveSafePath(root, bad);
        }
        catch (UnauthorizedAccessException)
        {
            Console.WriteLine($"Blocked traversal attempt: {bad}");
        }
    }
}
finally
{
    Directory.Delete(root, recursive: true);
}

static string ResolveSafePath(string baseDir, string userPath)
{
    string rootFull = Path.GetFullPath(baseDir).TrimEnd(Path.DirectorySeparatorChar) + Path.DirectorySeparatorChar;
    string targetFull = Path.GetFullPath(Path.Combine(rootFull, userPath));
    if (!targetFull.StartsWith(rootFull, StringComparison.OrdinalIgnoreCase))
        throw new UnauthorizedAccessException("Invalid path outside root directory.");
    return targetFull;
}
""", output=r"""
Loaded 2 prefs from safe path
Blocked traversal attempt: ../escape.txt
Blocked traversal attempt: /etc/passwd
""", explain=r"""
- Appending `Path.DirectorySeparatorChar` to `rootFull` stops sibling-prefix bypasses (such as `/data_secret` matching `/data`).
- Both relative `../` climbs and rooted paths `/etc/passwd` are caught cleanly.
"""),
], links=links("files", "json"))

QUIZ = L("Module 15 Assessment: Files, Streams and JSON", 25, r"""
## Learning objectives

Confirm your mastery of portable path handling, `IDisposable` stream management, lazy file iteration, and `System.Text.Json` configuration.

## Instructions

Answer each question before checking the explanation, paying special attention to security around `Path.Combine` and performance differences between `ReadAllLines` and `ReadLines`.
""", quiz=[
    Q("mcq", "Which method lazily streams a large text file one line at a time without loading the entire file into memory?", 2,
      "`File.ReadLines` returns an `IEnumerable<string>` that reads line-by-line on demand, unlike `ReadAllLines` (`string[]`) or `ReadAllText` (`string`).",
      options=["File.ReadAllText", "File.ReadAllLines", "File.ReadLines", "File.OpenRead"]),
    Q("truefalse", "`Path.Combine(\"/srv/uploads\", \"/etc/passwd\")` always returns a path inside `/srv/uploads`.", False,
      "If the second argument is rooted (`/etc/passwd`), `Path.Combine` ignores earlier arguments and returns `/etc/passwd`! Always validate with `Path.GetFullPath`."),
    Q("short", "Why should `JsonSerializerOptions` be stored in a `static readonly` field instead of instantiated in a tight loop?",
      "Each `JsonSerializerOptions` caches reflection/serialization metadata; creating a new instance per call destroys that cache and degrades throughput.",
      "This is explicitly recommended in official .NET performance guidance."),
    Q("debug", "A program writes rows with `new StreamWriter(path)` and immediately reads the file, finding 0 bytes on disk. Why?",
      "The `StreamWriter` was not disposed or flushed (missing `using`), so output remained in its internal buffer and the file handle stayed open.",
      "Wrap `StreamWriter` in a `using` block or `using var` declaration."),
    Q("mcq", "How do you serialize C# enum values as readable strings (`\"Active\"`) instead of integers (`0`) in `System.Text.Json`?", 1,
      "Add `new JsonStringEnumConverter()` to `options.Converters` (or apply `[JsonConverter(typeof(JsonStringEnumConverter))]`).",
      options=["Set EnumHandling = Strings", "Add JsonStringEnumConverter to options.Converters", "Set WriteIndented = true", "Use ToString() in the constructor"]),
])

ASSIGN = L("Assignment: Streaming Log Summarizer with JSON Report", 55, r"""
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
""", assignment={
    "title": "Streaming log summarizer with JSON report",
    "brief": "Stream log lines with `StreamWriter` / `File.ReadLines`, skip malformed entries safely, and serialize/reload a typed `LogSummaryReport` JSON file.",
    "requirements": [
        "Isolate all temporary files in a unique temp folder cleaned up in `finally`.",
        "Write logs via `using var writer = new StreamWriter(...)` and read via `File.ReadLines`.",
        "Count and skip malformed lines safely (`TryParse` on latency milliseconds).",
        "Serialize and deserialize `LogSummaryReport` using cached `JsonSerializerOptions` (`CamelCase`, `WriteIndented = true`).",
    ],
    "rubric": [("Proper IDisposable & temp cleanup", 25), ("Lazy File.ReadLines & malformed-line handling", 25),
               ("Accurate LINQ per-service metrics", 25), ("CamelCase JSON round-trip", 15),
               ("Clean output & zero warnings", 10)],
    "hints": ["Parse each line with `line.Split('|')` and `int.TryParse(parts[3], out int ms)`."],
    "solution": C("Log summarizer & JSON report reference solution", r"""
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
""", output=r"""
Skipped malformed lines: 2
  auth: count=2, errors=0, avgMs=15.0
  billing: count=2, errors=1, avgMs=150.0
""", explain=r"""
- Both `"CORRUPTED_LINE"` and `"BAD_NUM"` are counted as `skipped=2` without throwing.
- Re-reading `report.json` confirms the camelCase JSON round-trip restores all service totals accurately.
"""),
})

MODULE = M("Files, Streams and System.Text.Json", "Cross-platform Path helpers, IDisposable stream I/O, path safety and JsonSerializer.", [
    S("Concepts", "File/stream I/O and System.Text.Json serialization.", [L1, L2]),
    S("Practice", "Path traversal defense and JSON round-trip checks.", [PRACTICE]),
    S("Assessment", "Quiz and assignment for module 15.", [QUIZ, ASSIGN]),
])
