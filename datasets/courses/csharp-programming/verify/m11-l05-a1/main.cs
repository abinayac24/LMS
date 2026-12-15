var loader = new ConfigLoader();
loader.Reload("# App config\nhost = 127.0.0.1\nport = 8080\n");
Console.WriteLine($"Loaded port={loader.GetOptionalInt("port")}, missing={loader.GetOptionalInt("timeout")?.ToString() ?? "null"}");

foreach (string bad in new[] { "host = a\nbad_line\n", "port = 80\nport = 443\n" })
{
    try
    {
        loader.Reload(bad);
    }
    catch (ConfigParseException ex) when (ex.LineNumber >= 1)
    {
        Console.WriteLine($"Rejected line {ex.LineNumber}: {ex.Message}");
    }
}
Console.WriteLine($"Preserved port={loader.GetOptionalInt("port")}");

public sealed class ConfigParseException(int lineNumber, string message, Exception? inner = null)
    : Exception(message, inner)
{
    public int LineNumber { get; } = lineNumber;
}

public sealed class ConfigLoader
{
    private Dictionary<string, string> _values = new(StringComparer.OrdinalIgnoreCase);

    public void Reload(string text)
    {
        ArgumentNullException.ThrowIfNull(text);
        var fresh = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        string[] lines = text.Replace("\r\n", "\n").Split('\n');
        for (int i = 0; i < lines.Length; i++)
        {
            string line = lines[i].Trim();
            if (line.Length == 0 || line.StartsWith('#')) continue;
            int eq = line.IndexOf('=');
            if (eq < 0) throw new ConfigParseException(i + 1, "missing '='");
            string key = line[..eq].Trim();
            string val = line[(eq + 1)..].Trim();
            if (key.Length == 0) throw new ConfigParseException(i + 1, "empty key");
            if (!fresh.TryAdd(key, val)) throw new ConfigParseException(i + 1, $"duplicate key '{key}'");
        }
        _values = fresh;
    }

    public int? GetOptionalInt(string key)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(key);
        return _values.TryGetValue(key, out string? raw) && int.TryParse(raw, out int n) ? n : null;
    }
}
