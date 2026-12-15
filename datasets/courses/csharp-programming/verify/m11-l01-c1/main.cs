foreach (string? raw in new[] { "8080", "99999", "  ", "abc" })
{
    try
    {
        int port = ParsePort(raw);
        Console.WriteLine($"Valid port: {port}");
    }
    catch (ConfigException ex) when (ex.Field == "port")
    {
        Console.WriteLine($"Config error on '{ex.Field}': {ex.Message}");
    }
    catch (ArgumentException ex)
    {
        Console.WriteLine($"Arg error: {ex.Message}");
    }
}

static int ParsePort(string? raw)
{
    ArgumentException.ThrowIfNullOrWhiteSpace(raw);
    if (!int.TryParse(raw, out int port))
        throw new ConfigException("port", $"Not an integer: '{raw}'");
    if (port is < 1 or > 65535)
        throw new ConfigException("port", $"Out of range: {port}");
    return port;
}

public sealed class ConfigException(string field, string message, Exception? inner = null)
    : Exception(message, inner)
{
    public string Field { get; } = field;
}
