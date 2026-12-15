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

#### Example: Nullable reference type narrowing and ArgumentOutOfRangeException guards

```csharp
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
```

Expected output:

```text
Hello, Ash (3 chars)
Hello, Bilal (5 chars)
Guest
```

- Once `if (user is null) return "Guest";` runs, the compiler knows `user` is non-null on the following lines.
- `user.Nickname ?? user.FullName` safely resolves `string?` into a non-null `string`.
