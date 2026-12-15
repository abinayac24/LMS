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

#### Example: readonly struct, [Flags] enum and IDisposable using block

```csharp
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
```

Expected output:

```text
v1=Vec2 { X = 3, Y = 4 }, len=5.0, same=True
Perms=Read, Write, CanWrite=True, CanExec=False
IsDefined(99)? False
+ enter ImportBatch
  inside scope work...
- dispose ImportBatch
After using block.
```

- `using (var scope = ...)` calls `scope.Dispose()` deterministically right before `"After using block."` prints.
