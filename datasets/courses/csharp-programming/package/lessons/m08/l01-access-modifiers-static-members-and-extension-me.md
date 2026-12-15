## Learning objectives

By the end of this lesson you will be able to:

- choose accurately among C# access modifiers (`public`, `private`, `protected`, `internal`, `file`),
- organize stateless helpers and shared constants in `static` classes and `static` members,
- add fluent helper methods to existing types (including `string` and `IEnumerable<T>`) using **extension methods**.

## Access modifiers in C#

| Modifier | Who can access it | Typical use |
|---|---|---|
| `public` | Any code in any assembly | Public API surface |
| `private` | Only inside the containing class/struct | Backing fields, internal helpers |
| `protected` | Containing class + subclasses | Extensibility hooks |
| `internal` | Any code in the same project/assembly | Project-internal services |
| `file` (C# 11) | Only inside the same `.cs` source file | File-local helpers |

## Static classes and extension methods

A **`static class`** cannot be instantiated (`new`) and holds only `static` members (`Math`, `File`, `Path`). Inside a `static class`, putting **`this`** before the first parameter defines an **extension method** that can be called with dot-syntax on any instance of that type:

```csharp
public static class StringExtensions
{
    public static string Truncate(this string s, int maxLen)
        => s.Length <= maxLen ? s : s[..maxLen] + "...";
}
// Usage: "Hello World".Truncate(5) -> "Hello..."
```

Notice that `LINQ` (`Where`, `Select`, `OrderBy`) is implemented entirely as extension methods on `IEnumerable<T>`!

## Real-world application and common mistakes

Well-structured C# solutions expose minimal `public` contracts (`interface`s and domain classes), hide implementation helpers behind `internal` or `file`, and place pure domain/string helpers in extension classes for readable call chains. In multi-threaded servers, pair static sequence generators with `Interlocked.Increment(ref _seq)` so concurrent allocations never race.

Common mistakes:
- Putting mutable `static` fields (like caches, counters, or current-user globals) inside web-server classes without locking or thread-safe collections — `static` state lives for the lifetime of the entire process across ALL concurrent requests!
- Writing extension methods on `object` or overly generic types, polluting IDE IntelliSense everywhere instead of targeting a specific type like `string` or `IReadOnlyCollection<T>`.
- Putting `static class` helpers before top-level statements inside a single-file `Program.cs` script.

#### Example: Static registry counter and string extension methods

```csharp
Console.WriteLine("C# Extension Methods".Truncate(12));
Console.WriteLine($"Slug: {"  Hello, .NET 8!  ".ToSlug()}");

var t1 = new Ticket("Fix login");
var t2 = new Ticket("Add metrics");
Console.WriteLine($"#{t1.Id} {t1.Title}, #{t2.Id} {t2.Title}, Total={Ticket.CreatedCount}");

public class Ticket(string title)
{
    private static int _seq;
    public int Id { get; } = Interlocked.Increment(ref _seq);
    public string Title { get; } = title;
    public static int CreatedCount => _seq;
}

public static class StringExtensions
{
    public static string Truncate(this string s, int maxLen)
        => s.Length <= maxLen ? s : s[..maxLen] + "...";

    public static string ToSlug(this string s)
    {
        var chars = s.Trim().ToLowerInvariant()
            .Select(c => char.IsLetterOrDigit(c) ? c : '-')
            .ToArray();
        return string.Join('-', new string(chars).Split('-', StringSplitOptions.RemoveEmptyEntries));
    }
}
```

Expected output:

```text
C# Extension...
Slug: hello-net-8
#1 Fix login, #2 Add metrics, Total=2
```

- `Interlocked.Increment(ref _seq)` increments the shared static ID counter atomically across threads.
- Note in C# top-level `Program.cs` files, `static class` declarations must appear after top-level statements.
