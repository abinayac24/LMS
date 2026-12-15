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
