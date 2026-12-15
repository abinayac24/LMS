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
