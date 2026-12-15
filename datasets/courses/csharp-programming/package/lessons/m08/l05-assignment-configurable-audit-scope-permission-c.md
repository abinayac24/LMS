## Learning objectives

- combine `[Flags]` enums, `readonly record struct`, extension methods, `static` counters, and `IDisposable` `using` blocks in one cohesive utility,
- validate enum inputs safely with `Enum.IsDefined`,
- track nested audit scopes deterministically without global leaks.

## Design notes and edge cases

Build: (1) `[Flags] enum RolePerm`, (2) `readonly record struct AuthContext(string User, RolePerm Perms)` with an extension method `bool Can(this AuthContext ctx, RolePerm req)`, (3) an `IDisposable` `AuditSession` that logs entry/exit and increments a static completed-sessions counter on `Dispose()`, and (4) a test driver checking valid permissions, denied permissions, and safe disposal even when an exception occurs inside `using`. Protecting `Dispose()` with an idempotency guard (`if (_disposed) return; _disposed = true;`) guarantees static session totals remain exact even if a caller disposes a scope manually before unwinding.

## Assignment: Audit scope & permission utility

Implement `RolePerm` `[Flags]`, `AuthContext`, `Can` extension method, and `AuditSession : IDisposable` with exception-safe disposal verification.

### Requirements

1. Define `[Flags] enum RolePerm { None = 0, Read = 1, Write = 2, Export = 4, Admin = Read | Write | Export }`.
2. Define `readonly record struct AuthContext(string User, RolePerm Perms)` and extension method `bool Can(this AuthContext, RolePerm required)`.
3. Implement `AuditSession : IDisposable` tracking `ActiveSessions` and `CompletedSessions` static counters.
4. Verify `using var s = new AuditSession(...)` decrements `ActiveSessions` and increments `CompletedSessions` even when an inner block throws an exception.
5. Test parsing permission names via `Enum.TryParse(..., true, out RolePerm p) && Enum.IsDefined(p)` (or flag-bit validation) cleanly.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Flags enum & bitwise Can() extension | 25 |
| readonly record struct AuthContext | 15 |
| IDisposable AuditSession counters | 30 |
| Exception-safe using verification | 20 |
| Clean output & zero warnings | 10 |

### Hints

- Guard `Dispose()` with a `bool _disposed` flag so calling `Dispose()` twice never double-increments `CompletedSessions`!

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Audit scope reference solution

```csharp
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
```

Expected output:

```text
Asha can Read|Export? True
Asha can Write? False
[open] DailyReport
Inside s1: active=1
[close] DailyReport
After s1: active=0, done=1
[open] RiskyJob
[close] RiskyJob
Caught: simulated failure; active=0, done=2
```

- The `_disposed` guard makes `Dispose()` idempotent, and `using var s2` still closes `RiskyJob` cleanly when `InvalidOperationException` is thrown.
