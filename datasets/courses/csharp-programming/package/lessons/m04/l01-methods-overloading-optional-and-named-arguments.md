## Learning objectives

By the end of this lesson you will be able to:

- declare reusable methods (including expression-bodied `=>` methods) with clear parameter and return types,
- simplify calls using optional parameters, named arguments, and method overloading,
- return multiple values concisely using C# **value tuples** (`(int Min, int Max)`).

## Methods and expression bodies

In C# top-level `Program.cs` files, local functions can be declared directly; inside classes (Module 7), they become class methods. Single-expression helpers can use the concise `=>` syntax: `double Average(double a, double b) => (a + b) / 2.0;`.

## Optional parameters, named arguments and tuples

- **Optional parameters:** `string Greet(string name, string prefix = "Hello")`. Optional parameters must come after all required parameters.
- **Named arguments:** `CreateBox(width: 10, height: 4, filled: true)` makes boolean/numeric call sites self-documenting and allows skipping earlier optional parameters.
- **Value tuples:** Instead of creating a one-off class just to return two numbers, return `(int Min, int Max)` (`var (lo, hi) = MinMax(scores);`)!

## Real-world application and common mistakes

In C# top-level `Program.cs` files, local functions can be declared directly; note that local functions in the same scope cannot overload by parameter list, whereas overloaded helper methods belong cleanly inside a `static class`. Real-world APIs combine optional defaults, named arguments at boolean/numeric call sites (`CreateUser(name: "Asha", isAdmin: false)`), and named value tuples for lightweight summary statistics without extra boilerplate classes.

Common mistakes:
- Relying only on return type to overload two methods (`int Foo(int x)` vs `double Foo(int x)`) — C# requires differing parameter lists (count, types, or modifiers).
- Declaring overloaded top-level local functions instead of grouping overloads in a `class` or `struct`, causing `CS0128`.
- Calling `MinMax` on an empty array without guarding `.Length == 0` first.
- Putting optional parameters before required parameters (the compiler rejects `void Log(string prefix = "INFO", string msg)`).

#### Example: Expression-bodied methods, named args, overloading and tuples

```csharp
string FormatMoney(decimal amount, string currency = "USD", int decimals = 2)
    => $"{currency} {amount.ToString($"F{decimals}")}";

(int Min, int Max, double Avg) Summarize(int[] values)
{
    if (values.Length == 0) return (0, 0, 0.0);
    int lo = values[0], hi = values[0];
    long sum = 0;
    foreach (int v in values)
    {
        if (v < lo) lo = v;
        if (v > hi) hi = v;
        sum += v;
    }
    return (lo, hi, (double)sum / values.Length);
}

Console.WriteLine(FormatMoney(42.5m));
Console.WriteLine(FormatMoney(1500m, decimals: 0, currency: "JPY"));
Console.WriteLine($"Overloads: {Ops.MaxOf(3, 9)} / {Ops.MaxOf(2.5, 1.4)}");

var (min, max, avg) = Summarize([10, 4, 18, 8]);
Console.WriteLine($"min={min} max={max} avg={avg:F1}");

static class Ops
{
    public static int MaxOf(int a, int b) => a > b ? a : b;
    public static double MaxOf(double a, double b) => a > b ? a : b;
}
```

Expected output:

```text
USD 42.50
JPY 1500
Overloads: 9 / 2.5
min=4 max=18 avg=10.0
```

- Named arguments (`decimals: 0, currency: "JPY"`) can appear in any order and skip intermediate defaults cleanly.
- Deconstructing `var (min, max, avg) = Summarize(...)` unpacks the named tuple fields directly.
