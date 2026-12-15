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
