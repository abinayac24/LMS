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
