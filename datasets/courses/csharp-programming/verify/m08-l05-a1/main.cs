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
