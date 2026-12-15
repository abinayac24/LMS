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
