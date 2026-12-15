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

#### Example: Solutions 1, 2, 3 & 5: params, TryParsePositive, recursive palindrome and binary search

```csharp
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
```

Expected output:

```text
Mean: 20, Empty: 0
TryParsePositive('42'): True (42), ('-3'): False
DigitSum(90417) = 21
Palindrome 'radar': True, 'hello': False
Search 18: 3, 9: -1
```

- `mid = lo + (hi - lo) / 2` avoids integer overflow on huge arrays compared to `(lo + hi) / 2`.
