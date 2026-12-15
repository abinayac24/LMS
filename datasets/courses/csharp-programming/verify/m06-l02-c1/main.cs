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
