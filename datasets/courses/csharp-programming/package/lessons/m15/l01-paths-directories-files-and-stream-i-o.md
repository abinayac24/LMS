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

#### Example: Path.Combine, Directory, StreamWriter and lazy File.ReadLines

```csharp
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
```

Expected output:

```text
File name: events.csv | Extension: .csv
Error rows: 1 -> ERROR,Timeout contacting cache
```

- Wrapping `StreamWriter` in a `using` block flushes buffers and closes the file handle before `File.ReadLines` reads it.
- The `finally` block guarantees temporary directory cleanup even if an error is thrown.
