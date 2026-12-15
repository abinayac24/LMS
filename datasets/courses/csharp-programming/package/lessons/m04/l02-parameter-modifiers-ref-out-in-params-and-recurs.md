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

#### Example: ref swap, out TryDivide, params Sum and memoized recursion

```csharp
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
```

Expected output:

```text
After swap: x=25, y=10
15 / 4 = 3.75
15 / 0 ok? False
SumAll(2, 4, 6, 8) = 20
Fib(45) = 1134903170
```

- `TryDivide(15, 0, out _)` uses `_` as an inline discard when only the boolean success return is needed.
- Memoizing `Fib` computes `Fib(45)` instantly in linear time instead of ~2 billion recursive calls.
