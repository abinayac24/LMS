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
