## Learning objectives

By the end of this lesson you will be able to:

- catch specific exceptions cleanly using `try`, `catch`, `when` exception filters, and `finally`,
- rethrow exceptions properly with `throw;` (preserving the original stack trace, unlike `throw ex;`),
- define custom exception classes and use modern .NET throw helpers (`ArgumentNullException.ThrowIfNull`).

## `throw;` vs `throw ex;` and `when` filters

When logging and rethrowing inside a `catch (Exception ex)` block, **always write `throw;`**, never `throw ex;`! `throw ex;` resets the stack trace to the `catch` line and hides where the bug actually happened.

C# also supports **exception filters** (`catch (HttpRequestException ex) when (ex.StatusCode == System.Net.HttpStatusCode.NotFound)`), which evaluate the condition *before* unwinding the stack!

## Modern .NET 8 throw helpers

Instead of verbose `if (arg is null) throw new ArgumentNullException(nameof(arg));`, .NET 8 provides concise single-line guards:
- `ArgumentNullException.ThrowIfNull(arg);`
- `ArgumentException.ThrowIfNullOrWhiteSpace(name);`
- `ArgumentOutOfRangeException.ThrowIfNegativeOrZero(qty);`

## Real-world application and common mistakes

Robust backend APIs validate inputs upfront at method boundaries with `Argument...ThrowIf...`, catch only recoverable transport/domain exceptions using `when` filters (for example retrying only HTTP 429 or transient timeouts while letting HTTP 400 fail immediately), and rethrow unexpected failures cleanly with `throw;` so telemetry captures the exact failing call site and method line. Keeping custom domain exceptions `sealed` and passing optional `Exception? inner = null` gives callers explicit error fields such as `ex.Field` without writing ad-hoc string parsing.

Common mistakes:
- Writing a bare `catch (Exception) { }` block that swallows bugs silently and leaves corrupted state behind.
- Writing `throw ex;` instead of bare `throw;`, destroying original call frames in error logs.
- Using exceptions for ordinary predictable control flow (like parsing user integers or missing dictionary entries — prefer `int.TryParse` and `TryGetValue`!).

#### Example: Custom Exception, when filter, throw; and .NET 8 throw helpers

```csharp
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
```

Expected output:

```text
Valid port: 8080
Config error on 'port': Out of range: 99999
Arg error: The value cannot be an empty string or composed entirely of whitespace. (Parameter 'raw')
Config error on 'port': Not an integer: 'abc'
```

- `ArgumentException.ThrowIfNullOrWhiteSpace(raw)` rejects `"  "` cleanly before `int.TryParse`.
- `when (ex.Field == "port")` lets `catch` inspect properties on the exception before matching.
