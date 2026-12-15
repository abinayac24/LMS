## Learning objectives

By the end of this lesson you will be able to:

- spot and fix subtle correctness bugs involving `decimal` precision, closure capture, deferred LINQ, and unclosed resources,
- refactor brittle procedural loops into testable, exception-safe methods with clear guard clauses,
- write clean regression checks confirming every bug fix stays green permanently.

## Guided code review drill

Inspect and fix four classic production anti-patterns in C# codebases before verifying each behavior with automated checks:
1. **Binary floating-point money bug**: IEEE-754 binary `double` cannot represent `0.1` or `0.2` exactly (`0.1 + 0.2 != 0.3`), introducing fractional cent errors across invoices and tax summations. Replacing `double` with base-10 `decimal` (`0.10m + 0.20m == 0.30m`) guarantees exact decimal rounding.
2. **Loop-closure bug**: Capturing a shared `for` loop index `i` directly inside deferred lambdas causes every callback to evaluate the post-loop counter value. Copying into a loop-local variable `int copy = i;` inside the block ensures each closure binds to its own slot.
3. **Unbuffered/undisposed writer + unmaterialized mutation bug**: Wrapping streams in `using var` flushes buffers deterministically on exit, and calling `.ToList()` materializes a stable LINQ snapshot before underlying collections mutate.
4. **Defensive empty-sequence handling**: Guarding zero denominators and chaining `.DefaultIfEmpty(0m)` before `.Average()`, `.Min()`, or `.Max()` prevents unexpected `DivideByZeroException` and `InvalidOperationException` crashes on empty inputs.

## Real-world application and common mistakes

Structured pre-merge code reviews catch these exact correctness bugs before they reach staging or production. Never test only populated happy-path lists — explicitly exercise empty collections, boundary zero/negative totals, null inputs, and failure unwind paths alongside regression assertions.

#### Example: Production bug fixes verified with regression assertions

```csharp
// Fix 1: decimal instead of double prevents penny drift
decimal subtotal = 0.10m + 0.20m;
if (subtotal != 0.30m) throw new Exception("Money precision mismatch");

// Fix 2: loop capture safe with foreach / local copy
var evaluators = new List<Func<int>>();
for (int i = 1; i <= 3; i++)
{
    int copy = i;
    evaluators.Add(() => copy * 10);
}
Console.WriteLine("Closures: " + string.Join(", ", evaluators.Select(fn => fn())));

// Fix 3: safe empty aggregation
decimal emptyAvg = Array.Empty<decimal>().DefaultIfEmpty(0m).Average();
Console.WriteLine($"Empty avg safe: {emptyAvg:F2} | Decimal exact: {subtotal:F2}");
```

Expected output:

```text
Closures: 10, 20, 30
Empty avg safe: 0.00 | Decimal exact: 0.30
```

- Every regression check passes deterministically: closures evaluate to `10, 20, 30`, `emptyAvg` stays `0.00`, and `0.10m + 0.20m == 0.30m`.
