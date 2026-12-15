from h import C, L, M, Q, S, links

L1 = L("Methods, Overloading, Optional and Named Arguments", 45, r"""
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
""", code=[
    C("Expression-bodied methods, named args, overloading and tuples", r"""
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
""", output=r"""
USD 42.50
JPY 1500
Overloads: 9 / 2.5
min=4 max=18 avg=10.0
""", explain=r"""
- Named arguments (`decimals: 0, currency: "JPY"`) can appear in any order and skip intermediate defaults cleanly.
- Deconstructing `var (min, max, avg) = Summarize(...)` unpacks the named tuple fields directly.
"""),
], links=links("methods", "tuples"))

L2 = L("Parameter Modifiers (`ref`, `out`, `in`, `params`) and Recursion", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- pass value types by reference using `ref`, return extra outputs using `out` (like `TryParse`), and pass large structs read-only with `in`,
- accept a variable number of arguments with `params T[]`,
- write and trace recursive methods with explicit base cases and memoization.

## `ref`, `out`, `in` and `params`

By default, C# passes arguments **by value** (copying numbers/structs, or copying the object reference). Parameter modifiers change that:

| Modifier | Caller must initialize first? | Callee must assign? | Typical use |
|---|---|---|---|
| `ref` | Yes | Optional | In-place `Swap(ref a, ref b)` |
| `out` | No (can declare inline: `out int n`) | **Yes** (before returning) | `TryParse(s, out int val)` pattern |
| `in` | Yes | Read-only (cannot modify) | Avoiding copies on large `struct`s |
| `params` | No (0 or more args or an array) | Read-only array | `Sum(1, 2, 3)` |

## Recursion and memoization

A recursive method solves a smaller instance of itself until reaching a **base case**. Naive double-recursion like `Fib(n - 1) + Fib(n - 2)` recalculates the same values exponentially unless you cache results in a dictionary or array (**memoization**).

## Real-world application and common mistakes

The `bool TryXxx(string input, out T result)` pattern is idiomatic across the entire .NET Base Class Library (`int.TryParse`, `Dictionary.TryGetValue`), avoiding exception overhead on expected malformed inputs. Passing `params` parameters makes helper functions ergonomic for small variable-length calls without manually allocating an array at every call site.

Common mistakes to watch out for:
- Using `ref` when returning a value or tuple is clearer and avoids unexpected aliasing side effects.
- Omitting or bypassing the base case in recursion (`StackOverflowException` cannot be caught in .NET and terminates the process immediately!).
- Forgetting to assign an `out` parameter on *every* exit branch before returning `false`.
""", code=[
    C("ref swap, out TryDivide, params Sum and memoized recursion", r"""
void Swap(ref int a, ref int b)
{
    (a, b) = (b, a);
}

bool TryDivide(double num, double den, out double result)
{
    if (den == 0.0) { result = 0.0; return false; }
    result = num / den;
    return true;
}

int SumAll(params int[] numbers)
{
    int total = 0;
    foreach (int n in numbers) total += n;
    return total;
}

var memo = new Dictionary<int, long> { [0] = 0, [1] = 1 };
long Fib(int n)
{
    if (memo.TryGetValue(n, out long cached)) return cached;
    long val = Fib(n - 1) + Fib(n - 2);
    memo[n] = val;
    return val;
}

int x = 10, y = 25;
Swap(ref x, ref y);
Console.WriteLine($"After swap: x={x}, y={y}");

if (TryDivide(15, 4, out double q)) Console.WriteLine($"15 / 4 = {q}");
Console.WriteLine($"15 / 0 ok? {TryDivide(15, 0, out _)}");
Console.WriteLine($"SumAll(2, 4, 6, 8) = {SumAll(2, 4, 6, 8)}");
Console.WriteLine($"Fib(45) = {Fib(45)}");
""", output=r"""
After swap: x=25, y=10
15 / 4 = 3.75
15 / 0 ok? False
SumAll(2, 4, 6, 8) = 20
Fib(45) = 1134903170
""", explain=r"""
- `TryDivide(15, 0, out _)` uses `_` as an inline discard when only the boolean success return is needed.
- Memoizing `Fib` computes `Fib(45)` instantly in linear time instead of ~2 billion recursive calls.
"""),
], links=links("params", "methods"))

PRACTICE = L("Practice: Methods and Recursion", 55, r"""
## Learning objectives

By the end of this practice lesson you will be able to:

- design clean `Try...` methods using `out` parameters and named value tuples,
- write recursive algorithms for digit sums, palindromes, and binary search,
- diagnose missing-`out` assignment errors and infinite recursion.

## Exercise 1 (beginner): `params` average helper

Write `double Mean(params double[] values)` returning `0.0` when zero arguments are passed.

## Exercise 2 (intermediate): Recursive palindrome & digit sum

Write recursive `int DigitSum(int n)` and `bool IsPalindrome(string s, int left, int right)`.

## Exercise 3 (intermediate): `TryParsePositiveInt` helper

Write `bool TryParsePositive(string raw, out int value)` returning `true` only when `raw` parses as an integer `> 0`.

## Exercise 4 (debugging): Unassigned `out` parameter

```csharp
bool TryGetFirst(int[] a, out int val)
{
    if (a.Length == 0) return false; // BUG: `val` was not assigned on this path!
    val = a[0];
    return true;
}
```

C# requires `out` parameters to be definitely assigned on **every** return path. Set `val = 0;` (or `val = default;`) before `return false;`.

## Exercise 5 (advanced): Real-world scenario, recursive binary search

Implement recursive `int BinarySearch(int[] sorted, int target, int lo, int hi)` returning the index or `-1`. Notice how `int mid = lo + (hi - lo) / 2;` avoids integer overflow on huge indices compared to `(lo + hi) / 2`, and always double-check your base condition `if (lo > hi) return -1;` so searches for missing elements terminate cleanly in $O(\log n)$ steps rather than recursing infinitely.

## Walkthrough and debugging checklist

Before executing the solutions:
- Trace `Mean()` with zero arguments to confirm the `values.Length == 0` guard returns `0.0` instead of dividing by zero (`NaN`).
- Check `TryParsePositive("-3", out int n)` to verify `int.TryParse` succeeds while `&& value > 0` rejects non-positive integers and resets `value = 0`.
- Remember that `DigitSum` assumes non-negative inputs (`Math.Abs` if negative values can occur) and every recursive function must narrow the problem strictly toward its base case on every branch.
""", code=[
    C("Solutions 1, 2, 3 & 5: params, TryParsePositive, recursive palindrome and binary search", r"""
double Mean(params double[] values)
{
    if (values.Length == 0) return 0.0;
    double sum = 0;
    foreach (double v in values) sum += v;
    return sum / values.Length;
}

bool TryParsePositive(string raw, out int value)
{
    if (int.TryParse(raw, out value) && value > 0) return true;
    value = 0;
    return false;
}

int DigitSum(int n) => n < 10 ? n : (n % 10) + DigitSum(n / 10);

bool IsPalindrome(string s, int l, int r)
{
    if (l >= r) return true;
    return s[l] == s[r] && IsPalindrome(s, l + 1, r - 1);
}

int BinarySearch(int[] sorted, int target, int lo, int hi)
{
    if (lo > hi) return -1;
    int mid = lo + (hi - lo) / 2;
    if (sorted[mid] == target) return mid;
    return sorted[mid] < target
        ? BinarySearch(sorted, target, mid + 1, hi)
        : BinarySearch(sorted, target, lo, mid - 1);
}

Console.WriteLine($"Mean: {Mean(10, 20, 30)}, Empty: {Mean()}");
Console.WriteLine($"TryParsePositive('42'): {TryParsePositive("42", out int p)} ({p}), ('-3'): {TryParsePositive("-3", out _)}");
Console.WriteLine($"DigitSum(90417) = {DigitSum(90417)}");
Console.WriteLine($"Palindrome 'radar': {IsPalindrome("radar", 0, 4)}, 'hello': {IsPalindrome("hello", 0, 4)}");
int[] arr = [3, 7, 12, 18, 25, 31];
Console.WriteLine($"Search 18: {BinarySearch(arr, 18, 0, arr.Length - 1)}, 9: {BinarySearch(arr, 9, 0, arr.Length - 1)}");
""", output=r"""
Mean: 20, Empty: 0
TryParsePositive('42'): True (42), ('-3'): False
DigitSum(90417) = 21
Palindrome 'radar': True, 'hello': False
Search 18: 3, 9: -1
""", explain=r"""
- `mid = lo + (hi - lo) / 2` avoids integer overflow on huge arrays compared to `(lo + hi) / 2`.
"""),
])

QUIZ = L("Quiz: Methods, Parameters and Recursion", 20, r"""
## Learning objectives

- test your understanding of overloading, named/optional parameters, tuples, `ref`/`out`/`params`, and recursion.

Answer every question before checking the answer key below.
""", quiz=[
    Q("mcq", "Which parameter modifier does NOT require the caller to initialize the variable before calling, and forces the method to assign it before returning?", 1,
      "`out` passes an uninitialized variable into the method, which must assign it on every return path.",
      options=["ref", "out", "in", "params"]),
    Q("truefalse", "Two C# methods can differ ONLY in their return type (e.g., `int Calc(int x)` and `double Calc(int x)`).", False,
      "Method overloads must differ in parameter count, parameter types, or parameter modifiers (`ref`/`out`), never return type alone."),
    Q("fill", "Which keyword lets a method accept zero or more comma-separated arguments as an array (`Sum(1, 2, 3)`)?", "params",
      "`params T[] args` must be the final parameter in the method signature."),
    Q("mcq", "What happens in .NET when unbounded recursion exhausts the call stack?", 2,
      "`.NET` throws `StackOverflowException`, which terminates the process immediately and cannot be caught.",
      options=["It returns default(T)", "It switches to iteration automatically", "StackOverflowException terminates the process", "It throws OutOfMemoryException"]),
    Q("debug", "Why does `void Log(string prefix = \"INFO\", string msg)` fail to compile?",
      "Optional parameters must appear *after* all required parameters (`void Log(string msg, string prefix = \"INFO\")`).",
      "Required parameters always precede optional ones."),
    Q("output", "What does `var (a, b) = (10, 20); (a, b) = (b, a); Console.WriteLine($\"{a},{b}\");` print?", "20,10",
      "Tuple deconstruction swaps both values cleanly in one expression."),
    Q("short", "When is `in` useful as a parameter modifier in C#?",
      "When passing large custom `struct`s by reference so the runtime avoids copying the struct while preventing the method from modifying it.",
      "Do not use `in` on small built-in primitives like `int` where copying is already 4 bytes."),
])

ASSIGN = L("Assignment: Loan & Statistics Method Library", 55, r"""
## Learning objectives

- build a clean set of modular helper methods combining `out`, `params`, optional/named arguments, tuples, and recursion,
- handle empty-array and invalid-input edge cases safely without crashes,
- format numeric results consistently.

## Design notes and edge cases

Implement: (1) `TryComputeEmi(decimal principal, double annualRatePct, int months, out decimal monthlyEmi)` rejecting invalid non-positive principal/months, (2) `(int Min, int Max, double Mean) Analyze(params int[] nums)`, (3) recursive `long Power(long b, int exp)` using fast exponentiation by squaring, and (4) overloaded `Describe(int)` / `Describe(double)` formatters placed cleanly inside a static helper class (`Formatter`). Drive all helpers from top-level statements and print clean verified results covering both valid loans, 0%-interest edge cases, empty parameter arrays, and negative principal rejection.
""", assignment={
    "title": "Loan and statistics method library",
    "brief": "Implement `TryComputeEmi`, `Analyze`, recursive `Power`, and overloaded `Describe` helpers in C#.",
    "requirements": [
        "`TryComputeEmi` validates `principal > 0 && months > 0 && annualRatePct >= 0`, computes monthly EMI (`0` interest handled as `principal / months` without division by zero!), and assigns `out decimal emi`.",
        "`Analyze(params int[] nums)` returns `(Min, Max, Mean)` safely (returning `(0, 0, 0.0)` when empty).",
        "`long Power(long b, int exp)` uses recursion (`exp == 0` -> `1`, even `exp` squares `Power(b, exp / 2)`).",
        "Overload `Describe(int)` (even/odd) and `Describe(double)` (rounded to 1 decimal).",
        "Verify normal, zero-interest, invalid-input, and empty-params cases cleanly.",
    ],
    "rubric": [("TryComputeEmi validation & 0% branch", 30), ("Analyze tuple & empty guard", 25),
               ("Recursive fast Power", 25), ("Overloads & clean formatting", 10),
               ("Zero compiler warnings", 10)],
    "hints": ["Use `Math.Pow(1 + r, months)` for standard compound interest when `annualRatePct > 0`."],
    "solution": C("Loan and statistics reference solution", r"""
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
""", output=r"""
EMI 9%: 8745.15
EMI 0%: 1000.00
Invalid EMI ok? False
Stats: min=3, max=29, mean=14.0
Empty stats: (0, 0, 0)
2^10 = 1024, 3^5 = 243
7 is odd
3.1
""", explain=r"""
- `TryComputeEmi` handles 0% interest cleanly without dividing by `1^n - 1 = 0`, and fast recursive `Power` computes $b^{exp}$ in $O(\log exp)$ calls.
"""),
})

MODULE = M("Methods, Parameters and Recursion", "Methods, overloading, named/optional args, value tuples, ref/out/in/params and recursion.", [
    S("Concepts", "Methods, parameter modifiers and recursion.", [L1, L2]),
    S("Practice", "Exercises on methods and recursion.", [PRACTICE]),
    S("Assessment", "Quiz and assignment for module 4.", [QUIZ, ASSIGN]),
])
