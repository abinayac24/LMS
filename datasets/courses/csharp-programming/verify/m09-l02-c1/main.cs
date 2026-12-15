ReportExporter csv = new CsvExporter();
Console.WriteLine(csv.Export(["Asha", "Bilal"]));

var k1 = new TagKey("NET", 8);
var k2 = new TagKey("net", 8);
Console.WriteLine($"TagKey equal? {k1.Equals(k2)}, set count: {new HashSet<TagKey> { k1, k2 }.Count}");

public abstract class ReportExporter
{
    public string Export(IEnumerable<string> rows)
        => $"{Header()}\n{FormatBody(rows)}";

    protected virtual string Header() => "--- REPORT ---";
    protected abstract string FormatBody(IEnumerable<string> rows);
}

public sealed class CsvExporter : ReportExporter
{
    protected override string Header() => "index,name";
    protected override string FormatBody(IEnumerable<string> rows)
        => string.Join('\n', rows.Select((r, i) => $"{i + 1},{r}"));
}

public sealed class TagKey(string code, int version)
{
    public string Code { get; } = code;
    public int Version { get; } = version;

    public override bool Equals(object? obj)
        => obj is TagKey other && Code.Equals(other.Code, StringComparison.OrdinalIgnoreCase) && Version == other.Version;

    public override int GetHashCode()
        => HashCode.Combine(Code.ToUpperInvariant(), Version);
}
