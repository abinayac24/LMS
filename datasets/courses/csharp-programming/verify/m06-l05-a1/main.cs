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
