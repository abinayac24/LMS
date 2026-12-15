## Learning objectives

By the end of this lesson you will be able to:

- write type-safe generic classes (`Box<T>`, `Result<T>`) and generic methods (`Swap<T>`) without boxing or `object` casts,
- constrain generic type parameters with `where T : ...` (`notnull`, `struct`, `class`, `new()`, `IComparable<T>`),
- return `default(T)` / `default` cleanly for generic fallback scenarios.

## Why generics beat `object`

Before generics, containers stored `object`: putting an `int` into an `ArrayList` **boxed** it onto the heap and retrieving it required an unsafe `(int)` cast. With `List<int>` or a custom `Stack<T>`, the .NET JIT generates specialized machine code — **type safety at compile time** AND **zero boxing overhead** for value types!

## Constraining `T` with `where`

Inside an unconstrained `T`, you can only use `System.Object` members (`ToString`, `Equals`). Add `where` constraints to unlock capabilities safely:

| Constraint | Meaning | Unlocks |
|---|---|---|
| `where T : IComparable<T>` | Type supports ordering | `a.CompareTo(b) < 0` inside generic `Min`/`Sort` |
| `where T : IEquatable<T>` | Type supports typed `Equals(T)` | Fast equality without boxing |
| `where T : class` / `struct` | Reference type / Value type | `T?` nullable semantics |
| `where T : new()` | Has parameterless constructor | `new T()` factory creation |
| `where T : notnull` | Non-nullable key/value | Required by `Dictionary<TKey, TValue>` keys |

## Real-world application and common mistakes

Every built-in .NET collection (`List<T>`, `Dictionary<K, V>`, `Queue<T>`, `Channel<T>`), API response envelope (`Result<T>`), and serialization helper builds on constrained generics so compilers enforce types early without heap-boxing value types (`int`, `decimal`, `DateTime`).

Common mistakes to watch out for:
- Comparing unconstrained `T a == T b` with `==` (not allowed for generic `T`); use `EqualityComparer<T>.Default.Equals(a, b)` instead, which handles both nulls and value types cleanly without boxing!
- Forgetting `where T : IComparable<T>` when writing generic min, max, clamp, or binary-search helpers.
- Placing unnecessary `where T : new()` or `where T : class` constraints that prevent callers from reusing your utility with `record struct` or primitive types.

#### Example: Generic Result<T>, constrained MaxOf<T> and EqualityComparer<T>

```csharp
Console.WriteLine($"Max(3, 9) = {MaxOf(3, 9)}, Max(\"pear\", \"apple\") = {MaxOf("pear", "apple")}");
Console.WriteLine($"Index of 20: {IndexOf([10, 20, 30], 20)}");

var ok = Result<int>.Ok(42);
var err = Result<int>.Fail("not found");
Console.WriteLine($"ok={ok.IsSuccess}:{ok.Value}, err={err.IsSuccess}:{err.Error}");

static T MaxOf<T>(T a, T b) where T : IComparable<T>
    => a.CompareTo(b) >= 0 ? a : b;

static int IndexOf<T>(IReadOnlyList<T> items, T target)
{
    var cmp = EqualityComparer<T>.Default;
    for (int i = 0; i < items.Count; i++)
    {
        if (cmp.Equals(items[i], target)) return i;
    }
    return -1;
}

public sealed class Result<T>
{
    public bool IsSuccess { get; }
    public T? Value { get; }
    public string? Error { get; }
    private Result(bool ok, T? val, string? err) { IsSuccess = ok; Value = val; Error = err; }
    public static Result<T> Ok(T value) => new(true, value, null);
    public static Result<T> Fail(string error) => new(false, default, error);
}
```

Expected output:

```text
Max(3, 9) = 9, Max("pear", "apple") = pear
Index of 20: 1
ok=True:42, err=False:not found
```

- `EqualityComparer<T>.Default` handles both `null` reference types and value types (`int`, `struct`) with zero boxing.
- `where T : IComparable<T>` lets `MaxOf<T>` compare `int`, `double`, `string`, and `DateOnly` alike.
