## Learning objectives

By the end of this lesson you will be able to:

- pass behaviour as values using built-in generic delegates (`Action`, `Func<T, TResult>`, `Predicate<T>`),
- write concise lambda expressions `(x, y) => x + y` and understand variable capture in closures,
- build higher-order helper pipelines (`Filter`, `Retry`, `Pipeline`) cleanly without defining redundant custom delegate types.

## Built-in delegates: `Action` and `Func`

You rarely need to declare custom `delegate` types in modern C# because .NET provides standard ones:
- **`Action<T1, ...>`**: returns `void` (up to 16 input parameters).
- **`Func<T1, ..., TResult>`**: returns `TResult` (the **last** type argument is always the return type!).
- **`Predicate<T>`**: equivalent to `Func<T, bool>`, used by `List<T>.Find` / `RemoveAll`.

## Lambda closures and the loop-capture pitfall

A lambda expression `(x) => x * factor` captures outer variables (`factor`) by **variable reference**, not value! Just like JavaScript `var`, capturing a `for`-loop counter directly inside a lambda causes every lambda to see the final counter value unless you copy it to a loop-local variable (`int copy = i;`) or use `foreach` (which creates a fresh variable per iteration in C# 5+).

## Real-world application and common mistakes

Retry middleware, validation rules, LINQ predicates (`Where`, `Select`), and dependency factories (`Func<IService>`) rely heavily on `Func` and `Action` delegates so behavior composes cleanly without tiny single-method classes everywhere.

Common mistakes to watch carefully:
- Reversing `Func` type parameters (`Func<bool, int>` means `(bool) -> int`, NOT `(int) -> bool` — the return type is always LAST!).
- Capturing a mutating `for`-loop index variable `i` directly inside deferred lambdas instead of copying `int captured = i;` inside each iteration.
- Holding strong delegate closures over short-lived controllers or UI components from long-lived singletons without unsubscribing.

#### Example: Action, Func pipelines and closure loop-variable safety

```csharp
Func<decimal, decimal> addTax = p => p * 1.10m;
Func<decimal, decimal> round2 = p => Math.Round(p, 2);

var prices = new List<decimal> { 10m, 25.55m, 40m };
var finalPrices = TransformAll(prices, p => round2(addTax(p)));
Console.WriteLine("Taxed: " + string.Join(", ", finalPrices.Select(x => x.ToString("F2"))));

// Loop capture safe with loop-local copy
var actions = new List<Action>();
for (int i = 0; i < 3; i++)
{
    int captured = i;
    actions.Add(() => Console.Write($"{captured} "));
}
foreach (var act in actions) act();
Console.WriteLine();

static List<TOut> TransformAll<TIn, TOut>(IEnumerable<TIn> items, Func<TIn, TOut> map)
{
    var result = new List<TOut>();
    foreach (var item in items) result.Add(map(item));
    return result;
}
```

Expected output:

```text
Taxed: 11.00, 28.10, 44.00
0 1 2 
```

- Copying `int captured = i;` inside the `for` body gives each lambda its own distinct variable (`0 1 2` instead of `3 3 3`).
