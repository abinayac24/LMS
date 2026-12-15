## Learning objectives

- combine custom exception subclasses (`ConfigParseException`), `when` filters, `.NET 8` throw helpers, and `#nullable` flow safety in one cohesive module,
- preserve valid existing configuration on reload failure (atomic swap),
- report line-numbered errors cleanly without crashing.

## Design notes and edge cases

Implement `ConfigLoader` parsing `key=value` lines (ignoring blank lines and `#` comments). Throw `ConfigParseException(int LineNumber, string Message)` on missing `=`, blank key, or duplicate key, and use `when` filters + `try/catch/finally` cleanup tracking so valid existing configuration stays untouched when a bad reload fails. Pay special attention to `StringSplitOptions` and trimming: keys should reject empty strings after `.Trim()`, whereas values after the first `=` should handle `=` characters inside connection strings cleanly via `Split('=', 2)`.

## Assignment: Resilient INI config loader

Build `ConfigParseException` and `ConfigLoader` in C# 12 with atomic reload, nullable-safe `TryGetInt`, `when` filters, and cleanup guarantees.

### Requirements

1. Define `ConfigParseException(int lineNumber, string message, Exception? inner = null)` inheriting `Exception`.
2. Use `ArgumentNullException.ThrowIfNull` on public methods.
3. Parse `key=value` text ignoring blanks and `#` comments; throw `ConfigParseException` with 1-based line number on missing `=`, empty key, or duplicate key.
4. Implement `Reload(string text)` atomically: only replace internal dictionary after all lines parse cleanly.
5. Implement `int? GetOptionalInt(string key)` safely with nullable return type and demonstrate `when` filter handling.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Custom ConfigParseException & ThrowIfNull | 20 |
| Accurate line-numbered parser | 30 |
| Atomic reload preserving old config on error | 25 |
| Nullable GetOptionalInt & when filters | 15 |
| Clean output & zero warnings | 10 |

### Hints

- Build a fresh `Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)` inside `Reload` and swap `_values = next;` only at the very end.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Config loader reference solution

```csharp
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
```

Expected output:

```text
Loaded port=8080, missing=null
Rejected line 2: missing '='
Rejected line 2: duplicate key 'port'
Preserved port=8080
```

- Atomic swap `_values = fresh;` ensures failed reloads on bad syntax or duplicate keys never corrupt the working `8080` port setting.
