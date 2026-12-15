from h import C, L, M, Q, S, links

L1 = L("Exception Handling, Filters (`when`) and Custom Exceptions", 50, r"""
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
""", code=[
    C("Custom Exception, when filter, throw; and .NET 8 throw helpers", r"""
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
""", output=r"""
Valid port: 8080
Config error on 'port': Out of range: 99999
Arg error: The value cannot be an empty string or composed entirely of whitespace. (Parameter 'raw')
Config error on 'port': Not an integer: 'abc'
""", explain=r"""
- `ArgumentException.ThrowIfNullOrWhiteSpace(raw)` rejects `"  "` cleanly before `int.TryParse`.
- `when (ex.Field == "port")` lets `catch` inspect properties on the exception before matching.
"""),
], links=links("exceptions"))

L2 = L("Nullable Reference Types and Defensive Coding", 45, r"""
## Learning objectives

By the end of this lesson you will be able to:

- explain how C# **Nullable Reference Types (`#nullable enable`)** catch `NullReferenceException` bugs at compile time,
- distinguish `string` (expected non-null) from `string?` (explicitly nullable) and handle `string?` safely with `??`, `?.`, and `is not null`,
- use the null-forgiving operator `!` sparingly only when you have proven non-nullness to yourself.

## Compile-time null safety in .NET 8

In .NET 8 projects, `<Nullable>enable</Nullable>` is turned on by default. That changes the compiler's rules for reference types (`string`, classes):
- **`string name`**: the compiler warns if you assign `null` or forget to initialize it.
- **`string? nickname`**: explicitly documents *"this value may be `null`"* — the compiler warns if you access `nickname.Length` without checking `if (nickname is not null)` or `nickname?.Length ?? 0` first!

## Real-world application and common mistakes

Nullable reference types eliminate the vast majority of `NullReferenceException` crashes in production APIs before code even executes by turning unchecked dereferences into compile-time warnings. Pair `string?` return types (or `GetValueOrDefault`) cleanly with early returns (`if (user is null) return "Guest";`), null-conditional chaining (`?.`), and null-coalescing defaults (`??`) so every possible missing branch stays explicit to callers across API and service layers.

Common mistakes to watch carefully:
- Silencing compiler nullability warnings lazily by sprinkling `!` (`user!.Name!`) everywhere — treat `!` only as a last resort when you have personally guaranteed non-nullness and add `ArgumentNullException.ThrowIfNull(user)` at public API boundaries instead.
- Forgetting to pass the caught exception `ex` as `inner` when wrapping lower-level I/O failures (`new AppException("msg", ex)`), losing root-cause stack frames.
""", code=[
    C("Nullable reference type narrowing and ArgumentOutOfRangeException guards", r"""
var repo = new Dictionary<int, User> { [1] = new("Asha", "Ash"), [2] = new("Bilal", null) };

foreach (int id in new[] { 1, 2, 99 })
{
    Console.WriteLine(FormatGreeting(repo.GetValueOrDefault(id)));
}

static string FormatGreeting(User? user)
{
    if (user is null) return "Guest";
    string label = user.Nickname ?? user.FullName;
    return $"Hello, {label} ({label.Length} chars)";
}

public record User(string FullName, string? Nickname);
""", output=r"""
Hello, Ash (3 chars)
Hello, Bilal (5 chars)
Guest
""", explain=r"""
- Once `if (user is null) return "Guest";` runs, the compiler knows `user` is non-null on the following lines.
- `user.Nickname ?? user.FullName` safely resolves `string?` into a non-null `string`.
"""),
], links=links("nullable", "exceptions"))

PRACTICE = L("Practice: Exceptions and Null Safety", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- build custom exception classes preserving `InnerException` chains,
- protect methods with .NET 8 `Argument...ThrowIf...` helpers and nullable flow analysis,
- diagnose `throw ex;` stack-trace loss and unguarded `string?` dereferences.

## Exercise 1 (beginner): Throw helpers & `TryParse`

Write `CreateOrder(string sku, int qty)` using `ArgumentException.ThrowIfNullOrWhiteSpace(sku)` and `ArgumentOutOfRangeException.ThrowIfNegativeOrZero(qty)`.

## Exercise 2 (intermediate): Wrapping inner exceptions

Write `LoadSetting(string json)` wrapping `JsonException` inside a custom `SettingsException("Bad config", ex)` while keeping `ex` in `.InnerException`.

## Exercise 3 (intermediate): Safe nullable dictionary lookup

Look up optional user preferences in nested dictionaries using `?.` and `??` without triggering nullability warnings or `NullReferenceException`.

## Exercise 4 (debugging): `throw ex;` erasing the stack trace

```csharp
catch (IOException ex)
{
    Log(ex);
    throw ex; // BUG: destroys original stack trace!
}
```

Replace `throw ex;` with `throw;` so the original failing frame inside the I/O call stays intact in diagnostics.

## Exercise 5 (advanced): Real-world scenario, transactional rollback in `try/catch/finally`

Simulate a resource lock + step-2 failure that rolls back step-1 state in `catch`, releases the lock in `finally`, and rethrows cleanly with `throw;`. Verifying `lockOpen == False` after an exception confirms why deterministic `finally` cleanup guarantees prevent deadlocks or stuck file locks even under partial transaction faults.

## Walkthrough and engineering takeaways

- In Exercise 1, `.NET 8` static throw helpers capture the failing `ParamName` automatically via `[CallerArgumentExpression]`, eliminating copy-paste string bugs like `nameof(oldParam)`.
- In Exercise 2, wrapping low-level `JsonException` inside `SettingsException` keeps caller `catch` blocks focused on domain errors while `ex.InnerException` still exposes the underlying JSON failure details.
- In Exercise 4, `throw;` vs `throw ex;` makes the difference between diagnosing faults in seconds vs guessing blindly from truncated crash logs.
""", code=[
    C("Solutions 1, 2 & 5: throw helpers, InnerException wrapping and finally rollback", r"""
using System.Text.Json;

try { CreateOrder(" ", 2); }
catch (ArgumentException ex) { Console.WriteLine($"Ex1 blank sku: {ex.GetType().Name}"); }

try { CreateOrder("KB-1", 0); }
catch (ArgumentOutOfRangeException ex) { Console.WriteLine($"Ex1 bad qty: {ex.ParamName}"); }

try { LoadPort("{bad"); }
catch (SettingsException ex) { Console.WriteLine($"Ex2: {ex.Message} -> inner={ex.InnerException?.GetType().Name}"); }

var state = new Ledger(100);
try
{
    state.TransferWithFault(40);
}
catch (InvalidOperationException ex)
{
    Console.WriteLine($"Ex5 caught: {ex.Message}, balance={state.Balance}, lockOpen={state.LockOpen}");
}

static void CreateOrder(string sku, int qty)
{
    ArgumentException.ThrowIfNullOrWhiteSpace(sku);
    ArgumentOutOfRangeException.ThrowIfNegativeOrZero(qty);
}

static int LoadPort(string json)
{
    try
    {
        using var doc = JsonDocument.Parse(json);
        return doc.RootElement.GetProperty("port").GetInt32();
    }
    catch (JsonException ex)
    {
        throw new SettingsException("Failed to parse settings JSON", ex);
    }
}

public sealed class SettingsException(string msg, Exception inner) : Exception(msg, inner);

public sealed class Ledger(int initial)
{
    public int Balance { get; private set; } = initial;
    public bool LockOpen { get; private set; }
    public void TransferWithFault(int amt)
    {
        LockOpen = true;
        int snapshot = Balance;
        try
        {
            Balance -= amt;
            throw new InvalidOperationException("remote ledger timeout");
        }
        catch
        {
            Balance = snapshot;
            throw;
        }
        finally
        {
            LockOpen = false;
        }
    }
}
""", output=r"""
Ex1 blank sku: ArgumentException
Ex1 bad qty: qty
Ex2: Failed to parse settings JSON -> inner=JsonReaderException
Ex5 caught: remote ledger timeout, balance=100, lockOpen=False
""", explain=r"""
- `catch { Balance = snapshot; throw; }` rolls back `Balance` to `100`, `finally` clears `LockOpen = false`, and `throw;` preserves the original stack trace.
"""),
])

QUIZ = L("Quiz: Exception Handling and Null Safety", 20, r"""
## Learning objectives

- test your understanding of `try/catch/finally`, `when` filters, `throw;`, `.NET 8` throw helpers, and nullable reference types.

Answer every question before checking the answer key below.
""", quiz=[
    Q("mcq", "What is the difference between `throw;` and `throw ex;` inside a `catch (Exception ex)` block?", 1,
      "`throw;` preserves the original stack trace; `throw ex;` resets the stack trace to the `catch` block.",
      options=["They are identical", "throw; preserves the original stack trace, whereas throw ex; overwrites it", "throw ex; runs finally twice", "throw; only works for ArgumentException"]),
    Q("truefalse", "When `<Nullable>enable</Nullable>` is active, `string` and `string?` have identical null-checking rules in the compiler.", False,
      "`string` warns on potential `null` assignment/dereference; `string?` warns if you dereference without a null check."),
    Q("fill", "Which .NET 8 static guard checks both `null` and whitespace-only strings in one call (`ArgumentException.______(s)`)?", "ThrowIfNullOrWhiteSpace",
      "`ArgumentException.ThrowIfNullOrWhiteSpace(s)` throws `ArgumentNullException` on `null` and `ArgumentException` on empty/whitespace."),
    Q("mcq", "When does a `catch (SqlException ex) when (ex.Number == 4060)` filter run?", 0,
      "The `when` filter evaluates before stack unwinding; if false, the stack stays intact while searching outer handlers.",
      options=["Before unwinding the stack into the catch body", "After finally executes", "Only in Release builds", "Only if InnerException is null"]),
    Q("debug", "Why is using `int.Parse(userText)` inside a `try/catch` loop worse than `int.TryParse(userText, out int n)`?",
      "Exceptions carry heavy stack-capture overhead and clutter control flow; use `TryParse` for routine expected validation.",
      "Reserve exceptions for truly exceptional failures."),
    Q("truefalse", "A `finally` block executes even if the `try` or `catch` block executes a `return` statement.", True,
      "`finally` always runs before control leaves the `try/catch/finally` construct."),
    Q("short", "Why should you pass `inner` to `new MyDomainException(\"msg\", inner)` when rethrowing a lower-level failure?",
      "Attaching `inner` preserves the root-cause exception type, message, and stack trace on `.InnerException` for diagnostics.",
      "Never discard lower-level failure context."),
])

ASSIGN = L("Assignment: Resilient Configuration & Input Validator", 55, r"""
## Learning objectives

- combine custom exception subclasses (`ConfigParseException`), `when` filters, `.NET 8` throw helpers, and `#nullable` flow safety in one cohesive module,
- preserve valid existing configuration on reload failure (atomic swap),
- report line-numbered errors cleanly without crashing.

## Design notes and edge cases

Implement `ConfigLoader` parsing `key=value` lines (ignoring blank lines and `#` comments). Throw `ConfigParseException(int LineNumber, string Message)` on missing `=`, blank key, or duplicate key, and use `when` filters + `try/catch/finally` cleanup tracking so valid existing configuration stays untouched when a bad reload fails. Pay special attention to `StringSplitOptions` and trimming: keys should reject empty strings after `.Trim()`, whereas values after the first `=` should handle `=` characters inside connection strings cleanly via `Split('=', 2)`.
""", assignment={
    "title": "Resilient INI config loader",
    "brief": "Build `ConfigParseException` and `ConfigLoader` in C# 12 with atomic reload, nullable-safe `TryGetInt`, `when` filters, and cleanup guarantees.",
    "requirements": [
        "Define `ConfigParseException(int lineNumber, string message, Exception? inner = null)` inheriting `Exception`.",
        "Use `ArgumentNullException.ThrowIfNull` on public methods.",
        "Parse `key=value` text ignoring blanks and `#` comments; throw `ConfigParseException` with 1-based line number on missing `=`, empty key, or duplicate key.",
        "Implement `Reload(string text)` atomically: only replace internal dictionary after all lines parse cleanly.",
        "Implement `int? GetOptionalInt(string key)` safely with nullable return type and demonstrate `when` filter handling.",
    ],
    "rubric": [("Custom ConfigParseException & ThrowIfNull", 20), ("Accurate line-numbered parser", 30),
               ("Atomic reload preserving old config on error", 25), ("Nullable GetOptionalInt & when filters", 15),
               ("Clean output & zero warnings", 10)],
    "hints": ["Build a fresh `Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)` inside `Reload` and swap `_values = next;` only at the very end."],
    "solution": C("Config loader reference solution", r"""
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
""", output=r"""
Loaded port=8080, missing=null
Rejected line 2: missing '='
Rejected line 2: duplicate key 'port'
Preserved port=8080
""", explain=r"""
- Atomic swap `_values = fresh;` ensures failed reloads on bad syntax or duplicate keys never corrupt the working `8080` port setting.
"""),
})

MODULE = M("Exception Handling, Null Safety and Debugging", "try/catch/finally, when filters, throw; vs throw ex;, custom exceptions, ThrowIfNull and nullable reference types.", [
    S("Concepts", "Exceptions, throw helpers and nullable types.", [L1, L2]),
    S("Practice", "Exercises on error handling and null safety.", [PRACTICE]),
    S("Assessment", "Quiz and assignment for module 11.", [QUIZ, ASSIGN]),
])
