bool TryComputeEmi(decimal principal, double annualRatePct, int months, out decimal emi)
{
    if (principal <= 0 || months <= 0 || annualRatePct < 0)
    {
        emi = 0m;
        return false;
    }
    if (annualRatePct == 0)
    {
        emi = Math.Round(principal / months, 2);
        return true;
    }
    double r = annualRatePct / 12.0 / 100.0;
    double factor = Math.Pow(1.0 + r, months);
    double raw = (double)principal * r * factor / (factor - 1.0);
    emi = Math.Round((decimal)raw, 2);
    return true;
}

(int Min, int Max, double Mean) Analyze(params int[] nums)
{
    if (nums.Length == 0) return (0, 0, 0.0);
    int lo = nums[0], hi = nums[0];
    long sum = 0;
    foreach (int x in nums)
    {
        if (x < lo) lo = x;
        if (x > hi) hi = x;
        sum += x;
    }
    return (lo, hi, (double)sum / nums.Length);
}

long Power(long b, int exp)
{
    if (exp == 0) return 1;
    long half = Power(b, exp / 2);
    return exp % 2 == 0 ? half * half : b * half * half;
}

if (TryComputeEmi(100000m, 9.0, 12, out decimal emi1)) Console.WriteLine($"EMI 9%: {emi1:F2}");
if (TryComputeEmi(12000m, 0.0, 12, out decimal emi0)) Console.WriteLine($"EMI 0%: {emi0:F2}");
Console.WriteLine($"Invalid EMI ok? {TryComputeEmi(-100m, 5.0, 12, out _)}");

var stats = Analyze(14, 3, 29, 8, 16);
Console.WriteLine($"Stats: min={stats.Min}, max={stats.Max}, mean={stats.Mean:F1}");
Console.WriteLine($"Empty stats: {Analyze()}");
Console.WriteLine($"2^10 = {Power(2, 10)}, 3^5 = {Power(3, 5)}");
Formatter.Describe(7);
Formatter.Describe(3.14159);

static class Formatter
{
    public static void Describe(int n) => Console.WriteLine($"{n} is {(n % 2 == 0 ? "even" : "odd")}");
    public static void Describe(double d) => Console.WriteLine($"{d:F1}");
}
