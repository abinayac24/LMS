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

#### Example: Solutions 1, 2 & 5: int extensions, Flags permissions and safe Enum.TryParse

```csharp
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
```

Expected output:

```text
Ex1: 7 even=False, clamp(15,0,10)=10
Ex2 HasAll(View|Edit): True, Delete: False
Ex5 'paid' -> ok=True, val=Paid
Ex5 'SHIPPED' -> ok=True, val=Shipped
Ex5 '999' -> ok=False, val=999
Ex5 'unknown' -> ok=False, val=0
```

- Notice `Enum.TryParse<OrderState>("999", out var st)` returns `true` for numeric strings unless you also check `Enum.IsDefined(st)`!
