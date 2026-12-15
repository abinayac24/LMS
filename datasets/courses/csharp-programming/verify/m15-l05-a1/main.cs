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
