## Learning objectives

By the end of this lesson you will be able to:

- replace unsafe `(Type)x` casts with `is` type-pattern checks (`if (shape is Circle c)`),
- match nested object properties, relational bounds, and logical `and` / `or` / `not` patterns in `switch` expressions,
- match array/span sequences using C# 11 **list patterns** (`[var first, .., var last]`).

## Modern C# pattern matching

C# pattern matching inspects both **shape/type** and **values** safely in one concise expression:

| Pattern kind | Example | Meaning |
|---|---|---|
| Type + declaration | `if (obj is string s)` | Safe check + strongly typed `s` |
| Null check | `if (user is not null)` | Guaranteed not overloaded by custom `==` |
| Property pattern | `o is { Status: "paid", Total: > 100m }` | Inspects properties cleanly |
| Logical combinators | `c is >= 'a' and <= 'z' or >= 'A' and <= 'Z'` | Composes ranges without repeating the variable |
| List pattern (C# 11) | `args is ["--port", var p]` | Matches exact length & extracts elements |

## Real-world application and common mistakes

CLI flag parsers, event routers, AST evaluators, and validation rules become dramatically shorter and less bug-prone with property and list patterns (`if (user is not null)` is even safer than `user != null` because `is not null` can never be bypassed by an overloaded `operator !=`!). Combining `is` checks with property constraints (`string { Length: > 0 } s`) replaces null checks, casts, and property reads with one compiler-verified expression.

Common mistakes to watch carefully:
- Ordering broader pattern arms before narrower ones — always put `{ Role: "admin", Active: true }` ahead of `{ Role: "admin" }` so specific rules are never shadowed!
- Forgetting that `is [var head, .. var tail]` slices an array/span cleanly only on types supporting indexing (`arrays`, `List<T>`, `Span<T>`).

#### Example: Property patterns, logical patterns and C# 11 list patterns

```csharp
object[] events =
[
    new LoginEvent("Asha", true),
    new LoginEvent("Bilal", false),
    new PurchaseEvent(250m, true),
    "ping"
];

foreach (object ev in events)
{
    string msg = ev switch
    {
        LoginEvent { Success: true, User: var u } => $"Login ok: {u}",
        LoginEvent { Success: false, User: var u } => $"Login failed: {u}",
        PurchaseEvent { Vip: true, Amount: >= 100m } => "VIP high-value order",
        PurchaseEvent p => $"Order {p.Amount:F2}",
        string s when s.Length > 0 => $"Text: {s}",
        _ => "Unknown"
    };
    Console.WriteLine(msg);
}

// List patterns
int[] nums = [10, 20, 30, 40];
Console.WriteLine(nums is [10, .., 40] ? "Starts 10, ends 40" : "No match");

public record LoginEvent(string User, bool Success);
public record PurchaseEvent(decimal Amount, bool Vip);
```

Expected output:

```text
Login ok: Asha
Login failed: Bilal
VIP high-value order
Text: ping
Starts 10, ends 40
```

- `LoginEvent { Success: true, User: var u }` checks the runtime type, tests `Success`, and extracts `User` into `u` in one arm.
- `[10, .., 40]` uses the slice pattern `..` to match zero or more middle elements.
