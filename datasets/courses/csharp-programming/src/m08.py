from h import C, L, M, Q, S, links

L1 = L("Access Modifiers, Static Members and Extension Methods", 45, r"""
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
""", code=[
    C("Static registry counter and string extension methods", r"""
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
""", output=r"""
C# Extension...
Slug: hello-net-8
#1 Fix login, #2 Add metrics, Total=2
""", explain=r"""
- `Interlocked.Increment(ref _seq)` increments the shared static ID counter atomically across threads.
- Note in C# top-level `Program.cs` files, `static class` declarations must appear after top-level statements.
"""),
], links=links("access", "static"))

L2 = L("Structs, Enums (`[Flags]`) and Deterministic Cleanup (`IDisposable`)", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- contrast value types (`struct`, copied on assignment) with reference types (`class`, reference copied),
- define readable `enum` types and bitmask `[Flags]` enums with bitwise combinations,
- release unmanaged resources (files, streams, DB connections) deterministically with `using` and `IDisposable`.

## Structs vs Classes

A `class` variable holds a reference (two variables can point to the same object). A **`struct`** variable holds the data directly (assigning `b = a` copies all fields!). Keep custom `struct`s small (typically <= 16-32 bytes) and **`readonly`** (`public readonly struct Vector2`) so accidental copies never create hard-to-trace mutation bugs.

## Enums and `[Flags]`

An `enum` replaces magic integers (`0, 1, 2`) with named constants. Decorating an enum with `[Flags]` and power-of-two values (`1, 2, 4, 8`) lets callers combine permissions cleanly (`Permissions.Read | Permissions.Write`) and test them with `.HasFlag(...)`!

## Deterministic cleanup with `using` (`IDisposable`)

.NET's Garbage Collector frees managed memory automatically, yet OS handles (open files, sockets, database connections) must be closed **immediately** when you finish using them. Wrap any `IDisposable` object in `using var stream = File.OpenRead(path);` — C# automatically calls `stream.Dispose()` at the end of the enclosing scope, even if an exception is thrown!

## Real-world application and common mistakes

Permission bitmasks, financial coordinates (`readonly struct`), `DbConnection`/`StreamReader` scopes, and diagnostic timers are everyday .NET idioms. Notice that `using` translates directly at compile time into a `try { ... } finally { resource?.Dispose(); }` block, ensuring deterministic handle release even during early returns or exceptions.

Common mistakes to watch carefully:
- Casting untrusted integers straight to an enum (`(OrderState)99`) — C# succeeds silently at runtime! Always check `Enum.IsDefined` (note `[Flags]` combinations require bitwise mask checks rather than `Enum.IsDefined`).
- Writing large mutable `struct`s (`> 32` bytes) that get copied accidentally on every method argument or property getter, slowing hot loops and hiding lost updates.
- Forgetting `using` around `IDisposable` resources, leaking open files or TCP sockets.
""", code=[
    C("readonly struct, [Flags] enum and IDisposable using block", r"""
var v1 = new Vec2(3, 4);
var v2 = v1; // value copy!
Console.WriteLine($"v1={v1}, len={v1.Length():F1}, same={v1.Equals(v2)}");

var perms = FilePerms.Read | FilePerms.Write;
Console.WriteLine($"Perms={perms}, CanWrite={perms.HasFlag(FilePerms.Write)}, CanExec={perms.HasFlag(FilePerms.Execute)}");
Console.WriteLine($"IsDefined(99)? {Enum.IsDefined(typeof(OrderState), 99)}");

using (var scope = new TraceScope("ImportBatch"))
{
    Console.WriteLine("  inside scope work...");
}
Console.WriteLine("After using block.");

public readonly record struct Vec2(double X, double Y)
{
    public double Length() => Math.Sqrt(X * X + Y * Y);
}

[Flags]
public enum FilePerms { None = 0, Read = 1, Write = 2, Execute = 4 }
public enum OrderState { Draft = 1, Paid = 2, Shipped = 3 }

public sealed class TraceScope : IDisposable
{
    private readonly string _label;
    public TraceScope(string label) { _label = label; Console.WriteLine($"+ enter {_label}"); }
    public void Dispose() => Console.WriteLine($"- dispose {_label}");
}
""", output=r"""
v1=Vec2 { X = 3, Y = 4 }, len=5.0, same=True
Perms=Read, Write, CanWrite=True, CanExec=False
IsDefined(99)? False
+ enter ImportBatch
  inside scope work...
- dispose ImportBatch
After using block.
""", explain=r"""
- `using (var scope = ...)` calls `scope.Dispose()` deterministically right before `"After using block."` prints.
"""),
], links=links("structs", "enums"))

PRACTICE = L("Practice: Static, Structs, Enums and Extensions", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- write clean extension methods on strings and numeric/collection types,
- model domain states and permissions using `enum` and `[Flags]`,
- diagnose mutable-`struct` copy traps and unchecked enum casts.

## Exercise 1 (beginner): `int` extension methods

Write `IsEven()` and `Clamp(int min, int max)` as extension methods on `int`.

## Exercise 2 (intermediate): `[Flags]` role permissions

Define `[Flags] enum Access { None = 0, View = 1, Edit = 2, Delete = 4, Admin = View | Edit | Delete }` and write a helper checking `HasAll(Access user, Access required)`.

## Exercise 3 (intermediate): `IDisposable` timer/logger

Implement a `ScopeTimer : IDisposable` that records `Environment.TickCount64` (or deterministic counter) on enter and logs exit cleanly inside a `using` block.

## Exercise 4 (debugging): Mutable struct lost-update trap

```csharp
var list = new List<MutableCounter> { new MutableCounter() };
// list[0].Count++; // Compile error: CS1612 Cannot modify return value of 'List<MutableCounter>.this[int]' because it is not a variable!
```

Because `List<T>`'s indexer returns a **copy** of a `struct`, mutating `list[0]` would modify a discarded temporary! Make value structs **`readonly`** (or use a `class` when mutable identity is wanted).

## Exercise 5 (advanced): Real-world scenario, safe `Enum.TryParse` API mapper

Parse incoming status strings case-insensitively (`Enum.TryParse<OrderState>(raw, ignoreCase: true, out var st)`) while rejecting raw integer strings like `"999"` with `Enum.IsDefined`! Notice why both checks belong together: `Enum.TryParse` happily parses `"999"` into an invalid unnamed `OrderState` value unless you guard with `&& Enum.IsDefined(st)`.

## Walkthrough and engineering notes

- Notice in Exercise 1 that extension methods like `7.IsEven()` and `15.Clamp(0, 10)` work even on integer literals and respect standard precedence without modifying `System.Int32`.
- In Exercise 2, bitwise masking `(held & req) == req` accurately checks whether *all* requested flags exist simultaneously, unlike single equality (`held == req`), which would reject admins holding extra permissions.
- In Exercise 4, declaring `readonly struct` prevents compiler error CS1612 confusion upfront by forbidding in-place field mutations entirely.
""", code=[
    C("Solutions 1, 2 & 5: int extensions, Flags permissions and safe Enum.TryParse", r"""
Console.WriteLine($"Ex1: 7 even={7.IsEven()}, clamp(15,0,10)={15.Clamp(0, 10)}");

Access user = Access.View | Access.Edit;
Console.WriteLine($"Ex2 HasAll(View|Edit): {HasAll(user, Access.View | Access.Edit)}, Delete: {HasAll(user, Access.Delete)}");

foreach (string raw in new[] { "paid", "SHIPPED", "999", "unknown" })
{
    bool ok = Enum.TryParse<OrderState>(raw, ignoreCase: true, out var st) && Enum.IsDefined(st);
    Console.WriteLine($"Ex5 '{raw}' -> ok={ok}, val={st}");
}

bool HasAll(Access held, Access req) => (held & req) == req;

[Flags]
public enum Access { None = 0, View = 1, Edit = 2, Delete = 4, Admin = View | Edit | Delete }
public enum OrderState { Draft = 1, Paid = 2, Shipped = 3 }

public static class IntExtensions
{
    public static bool IsEven(this int n) => n % 2 == 0;
    public static int Clamp(this int n, int min, int max) => Math.Min(max, Math.Max(min, n));
}
""", output=r"""
Ex1: 7 even=False, clamp(15,0,10)=10
Ex2 HasAll(View|Edit): True, Delete: False
Ex5 'paid' -> ok=True, val=Paid
Ex5 'SHIPPED' -> ok=True, val=Shipped
Ex5 '999' -> ok=False, val=999
Ex5 'unknown' -> ok=False, val=0
""", explain=r"""
- Notice `Enum.TryParse<OrderState>("999", out var st)` returns `true` for numeric strings unless you also check `Enum.IsDefined(st)`!
"""),
])

QUIZ = L("Quiz: Encapsulation, Static, Structs and Enums", 20, r"""
## Learning objectives

- test your understanding of access modifiers, `static` classes, extension methods, `struct` vs `class`, `[Flags]` enums, and `IDisposable`.

Answer every question before checking the answer key below.
""", quiz=[
    Q("mcq", "What makes a method inside a `static class` an **extension method** for `string`?", 1,
      "Placing `this` before the first parameter (`this string s`) tells the C# compiler to expose it with dot-notation on `string` values.",
      options=["Marking the method virtual", "Prefixing the first parameter with `this` inside a top-level non-generic static class", "Inheriting from System.String", "Naming it Extension_..."]),
    Q("truefalse", "In C#, assigning one `struct` variable to another (`var b = a;`) copies the struct's data rather than sharing a single heap reference.", True,
      "`struct`s are value types; assignments pass copies."),
    Q("fill", "Which statement ensures `Dispose()` is called automatically when an `IDisposable` object leaves scope?", "using",
      "`using var x = ...;` or `using (var x = ...) { ... }` guarantees deterministic disposal."),
    Q("mcq", "Which attribute lets an `enum` combine bit-flags like `Read | Write` and format them cleanly in `ToString()`?", 2,
      "`[Flags]` marks a bitfield enum with power-of-two values.",
      options=["[Bitmask]", "[Serializable]", "[Flags]", "[EnumData]"]),
    Q("debug", "Why does `Enum.TryParse<Color>(\"999\", out var c)` return `true` even though `999` is not a named `Color`?",
      "`Enum.TryParse` accepts numeric strings as valid underlying enum values; always pair it with `Enum.IsDefined(c)` when validating external input.",
      "Checking `Enum.IsDefined` rejects undefined numeric integers."),
    Q("mcq", "Which access modifier restricts visibility strictly to the current `.cs` source file (introduced in C# 11)?", 3,
      "`file class Helper` limits visibility to that single file.",
      options=["private", "protected", "internal", "file"]),
    Q("short", "Why should custom `struct`s almost always be declared `readonly`?",
      "Because structs are copied by value on assignments, property accesses, and method calls; mutable structs frequently lead to silent edits on discarded temporary copies.",
      "Use `readonly record struct` for small immutable values and `class` for mutable entities."),
])

ASSIGN = L("Assignment: Configurable Audit Scope & Permission Checker", 55, r"""
## Learning objectives

- combine `[Flags]` enums, `readonly record struct`, extension methods, `static` counters, and `IDisposable` `using` blocks in one cohesive utility,
- validate enum inputs safely with `Enum.IsDefined`,
- track nested audit scopes deterministically without global leaks.

## Design notes and edge cases

Build: (1) `[Flags] enum RolePerm`, (2) `readonly record struct AuthContext(string User, RolePerm Perms)` with an extension method `bool Can(this AuthContext ctx, RolePerm req)`, (3) an `IDisposable` `AuditSession` that logs entry/exit and increments a static completed-sessions counter on `Dispose()`, and (4) a test driver checking valid permissions, denied permissions, and safe disposal even when an exception occurs inside `using`. Protecting `Dispose()` with an idempotency guard (`if (_disposed) return; _disposed = true;`) guarantees static session totals remain exact even if a caller disposes a scope manually before unwinding.
""", assignment={
    "title": "Audit scope & permission utility",
    "brief": "Implement `RolePerm` `[Flags]`, `AuthContext`, `Can` extension method, and `AuditSession : IDisposable` with exception-safe disposal verification.",
    "requirements": [
        "Define `[Flags] enum RolePerm { None = 0, Read = 1, Write = 2, Export = 4, Admin = Read | Write | Export }`.",
        "Define `readonly record struct AuthContext(string User, RolePerm Perms)` and extension method `bool Can(this AuthContext, RolePerm required)`.",
        "Implement `AuditSession : IDisposable` tracking `ActiveSessions` and `CompletedSessions` static counters.",
        "Verify `using var s = new AuditSession(...)` decrements `ActiveSessions` and increments `CompletedSessions` even when an inner block throws an exception.",
        "Test parsing permission names via `Enum.TryParse(..., true, out RolePerm p) && Enum.IsDefined(p)` (or flag-bit validation) cleanly.",
    ],
    "rubric": [("Flags enum & bitwise Can() extension", 25), ("readonly record struct AuthContext", 15),
               ("IDisposable AuditSession counters", 30), ("Exception-safe using verification", 20),
               ("Clean output & zero warnings", 10)],
    "hints": ["Guard `Dispose()` with a `bool _disposed` flag so calling `Dispose()` twice never double-increments `CompletedSessions`!"],
    "solution": C("Audit scope reference solution", r"""
var asha = new AuthContext("Asha", RolePerm.Read | RolePerm.Export);
Console.WriteLine($"Asha can Read|Export? {asha.Can(RolePerm.Read | RolePerm.Export)}");
Console.WriteLine($"Asha can Write? {asha.Can(RolePerm.Write)}");

using (var s1 = new AuditSession("DailyReport"))
{
    Console.WriteLine($"Inside s1: active={AuditSession.ActiveSessions}");
}
Console.WriteLine($"After s1: active={AuditSession.ActiveSessions}, done={AuditSession.CompletedSessions}");

try
{
    using var s2 = new AuditSession("RiskyJob");
    throw new InvalidOperationException("simulated failure");
}
catch (InvalidOperationException ex)
{
    Console.WriteLine($"Caught: {ex.Message}; active={AuditSession.ActiveSessions}, done={AuditSession.CompletedSessions}");
}

[Flags]
public enum RolePerm { None = 0, Read = 1, Write = 2, Export = 4, Admin = Read | Write | Export }

public readonly record struct AuthContext(string User, RolePerm Perms);

public static class AuthExtensions
{
    public static bool Can(this AuthContext ctx, RolePerm required) => (ctx.Perms & required) == required;
}

public sealed class AuditSession : IDisposable
{
    private bool _disposed;
    public static int ActiveSessions { get; private set; }
    public static int CompletedSessions { get; private set; }
    public string Name { get; }

    public AuditSession(string name)
    {
        Name = name;
        ActiveSessions++;
        Console.WriteLine($"[open] {Name}");
    }

    public void Dispose()
    {
        if (_disposed) return;
        _disposed = true;
        ActiveSessions--;
        CompletedSessions++;
        Console.WriteLine($"[close] {Name}");
    }
}
""", output=r"""
Asha can Read|Export? True
Asha can Write? False
[open] DailyReport
Inside s1: active=1
[close] DailyReport
After s1: active=0, done=1
[open] RiskyJob
[close] RiskyJob
Caught: simulated failure; active=0, done=2
""", explain=r"""
- The `_disposed` guard makes `Dispose()` idempotent, and `using var s2` still closes `RiskyJob` cleanly when `InvalidOperationException` is thrown.
"""),
})

MODULE = M("Encapsulation, Static Members, Structs and Enums", "Access modifiers, static classes, extension methods, structs vs classes, [Flags] enums and IDisposable.", [
    S("Concepts", "Access control, extension methods, structs, enums and IDisposable.", [L1, L2]),
    S("Practice", "Exercises on modifiers, structs, enums and disposal.", [PRACTICE]),
    S("Assessment", "Quiz and assignment for module 8.", [QUIZ, ASSIGN]),
])
