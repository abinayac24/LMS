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

#### Example: Path-traversal guard and JSON round-trip

```csharp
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
```

Expected output:

```text
Loaded 2 prefs from safe path
Blocked traversal attempt: ../escape.txt
Blocked traversal attempt: /etc/passwd
```

- Appending `Path.DirectorySeparatorChar` to `rootFull` stops sibling-prefix bypasses (such as `/data_secret` matching `/data`).
- Both relative `../` climbs and rooted paths `/etc/passwd` are caught cleanly.
