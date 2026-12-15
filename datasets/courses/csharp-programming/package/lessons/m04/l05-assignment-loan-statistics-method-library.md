## Learning objectives

- build a clean set of modular helper methods combining `out`, `params`, optional/named arguments, tuples, and recursion,
- handle empty-array and invalid-input edge cases safely without crashes,
- format numeric results consistently.

## Design notes and edge cases

Implement: (1) `TryComputeEmi(decimal principal, double annualRatePct, int months, out decimal monthlyEmi)` rejecting invalid non-positive principal/months, (2) `(int Min, int Max, double Mean) Analyze(params int[] nums)`, (3) recursive `long Power(long b, int exp)` using fast exponentiation by squaring, and (4) overloaded `Describe(int)` / `Describe(double)` formatters placed cleanly inside a static helper class (`Formatter`). Drive all helpers from top-level statements and print clean verified results covering both valid loans, 0%-interest edge cases, empty parameter arrays, and negative principal rejection.

## Assignment: Loan and statistics method library

Implement `TryComputeEmi`, `Analyze`, recursive `Power`, and overloaded `Describe` helpers in C#.

### Requirements

1. `TryComputeEmi` validates `principal > 0 && months > 0 && annualRatePct >= 0`, computes monthly EMI (`0` interest handled as `principal / months` without division by zero!), and assigns `out decimal emi`.
2. `Analyze(params int[] nums)` returns `(Min, Max, Mean)` safely (returning `(0, 0, 0.0)` when empty).
3. `long Power(long b, int exp)` uses recursion (`exp == 0` -> `1`, even `exp` squares `Power(b, exp / 2)`).
4. Overload `Describe(int)` (even/odd) and `Describe(double)` (rounded to 1 decimal).
5. Verify normal, zero-interest, invalid-input, and empty-params cases cleanly.

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| TryComputeEmi validation & 0% branch | 30 |
| Analyze tuple & empty guard | 25 |
| Recursive fast Power | 25 |
| Overloads & clean formatting | 10 |
| Zero compiler warnings | 10 |

### Hints

- Use `Math.Pow(1 + r, months)` for standard compound interest when `annualRatePct > 0`.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Loan and statistics reference solution

```csharp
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
```

Expected output:

```text
EMI 9%: 8745.15
EMI 0%: 1000.00
Invalid EMI ok? False
Stats: min=3, max=29, mean=14.0
Empty stats: (0, 0, 0)
2^10 = 1024, 3^5 = 243
7 is odd
3.1
```

- `TryComputeEmi` handles 0% interest cleanly without dividing by `1^n - 1 = 0`, and fast recursive `Power` computes $b^{exp}$ in $O(\log exp)$ calls.
