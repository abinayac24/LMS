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
